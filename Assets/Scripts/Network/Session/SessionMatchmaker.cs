using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using Cysharp.Threading.Tasks;
using Diagnostics;
using Network.Contracts;
using Unity.Services.Authentication;
using Unity.Services.Lobbies;
using Unity.Services.Lobbies.Models;
using Unity.Services.Matchmaker;
using Unity.Services.Matchmaker.Models;
using UnityEngine;
using Player = Unity.Services.Matchmaker.Models.Player;

namespace Network.Session {
    /// <summary>
    /// UGS matchmaker ticketing, backfill join-in-progress, and assignment handling.
    /// </summary>
    public sealed class SessionMatchmaker {
        private const string UgsMatchTypeKey = "matchType";
        private const string UgsTargetModeKey = "targetMode";
        private const string UgsLobbyStateKey = "lobbyState";
        private const string UgsBackfillAllowedKey = "backfillAllowed";

        private ISessionContext _ctx;
        private IMatchmakerSessionActions _actions;

        // Game-provided hooks for mode-specific matchmaking behavior.
        private static Func<string, int> resolveMaxPlayersForMode;
        private static Action<string> resetPublicRuntimeMatchSettings;

        /// <summary>
        /// Registers game-specific hooks used by the matchmaker for determining max players
        /// and resetting public runtime match settings for a given mode.
        /// </summary>
        public static void SetMatchmakerGameHooks(
            Func<string, int> resolveMaxPlayersHook,
            Action<string> resetPublicRuntimeMatchSettingsHook) {
            resolveMaxPlayersForMode = resolveMaxPlayersHook;
            resetPublicRuntimeMatchSettings = resetPublicRuntimeMatchSettingsHook;
        }

        private readonly MatchSearch _search = new();
        private string _matchmakerQueueName;
        private float _nextMatchLobbyQueryFailureLogTime;
        private float _nextMatchmakerPollFailureLogTime;

        private void DeleteTicket(string id) {
            _ctx.LaunchSessionTask(DeleteMatchmakerTicketAsync(id), "CancelMatchmaking/DeleteTicket");
        }

        public void CancelMatchmaking() {
            _search.Cancel(DeleteTicket);
            _matchmakerQueueName = null;
            if(_ctx.Phase != SessionPhase.InGame) {
                _ctx.SetFrontStatus(SessionPhase.Menu, "");
            }
        }

        public async UniTask StartMatchmakerQuickPlayAsync(string mode) {
            if(_ctx == null || _actions == null) return;

            CancelMatchmaking();
            var ct = _search.Begin(_ctx.SessionLifetimeToken);
            try {
                await SearchAsync(mode, ct);
            } catch(Exception) when(ct.IsCancellationRequested) {
                // A stale failure must not re-enable menu buttons during another search.
            } finally {
                _search.Finish(ct);
            }
        }

        private async UniTask SearchAsync(string mode, CancellationToken ct) {
            await _ctx.EnsureSignedInAsync();
            if(ct.IsCancellationRequested) return;
            PrepareQuickPlaySearchState(mode, out mode, out var maxPlayers);

            if(await TryJoinInProgressAsync(mode, maxPlayers, ct) || ct.IsCancellationRequested) {
                return;
            }

            if(!TryPrepareMatchmakerTicketRequest(mode, maxPlayers, out var attrs, out var players,
                   out var localPlayerId)) {
                return;
            }

            if(Debug.isDebugBuild) {
                DevLog.Log(
                    $"[UGS Matchmaker] Creating ticket. mode='{mode}' queue='{_matchmakerQueueName}' playerId='{localPlayerId}'");
            }

            var resp = await CreateMatchmakerTicketWithRetryAsync(attrs, players, ct);
            if(resp == null) {
                return;
            }

            if(!_search.AcceptTicket(ct, resp.Id, DeleteTicket)) return;
            if(string.IsNullOrEmpty(_search.TicketId)) {
                DevLog.LogError("[SessionManager] Matchmaker ticket id is empty.");
                CancelMatchmaking();
                return;
            }

            await PollMatchmakerTicketAsync(mode, maxPlayers, ct);
        }

        private void PrepareQuickPlaySearchState(string requestedMode, out string mode, out int maxPlayers) {
            mode = ResolveRequestedQuickPlayMode(requestedMode);
            maxPlayers = ResolveMaxPlayersForMode(mode);

            ResetPublicRuntimeMatchSettings(mode);
            _ctx.SetPrivateMatchMapPreset(false);

            _ctx.SetMatchmakingStartTime(Time.time);
            _ctx.SetFrontStatus(SessionPhase.Searching, $"Searching for {mode}...");
        }

        private bool TryPrepareMatchmakerTicketRequest(string mode, int maxPlayers,
            out Dictionary<string, object> attrs, out List<Player> players, out string localPlayerId) {
            attrs = null;
            players = null;
            localPlayerId = null;

            _matchmakerQueueName = GetQueueNameForMode(mode);
            if(string.IsNullOrEmpty(_matchmakerQueueName)) {
                CancelMatchmaking();
                DevLog.LogError("[SessionManager] Matchmaker queue name is empty.");
                return false;
            }

            FlowLog.Emit(FlowEventIds.QueueStarted,
                ("mode", mode),
                ("queue", _matchmakerQueueName),
                ("maxPlayers", maxPlayers));

            attrs = BuildMatchmakerTicketAttributes(mode);
            if(TryBuildMatchmakerPlayers(attrs, out localPlayerId, out players)) {
                return true;
            }

            DevLog.LogError("[SessionManager] Cannot start matchmaking: local UGS player id is unavailable.");
            CancelMatchmaking();
            return false;
        }

        private async UniTask<CreateTicketResponse> CreateMatchmakerTicketWithRetryAsync(
            Dictionary<string, object> attrs,
            List<Player> players, CancellationToken ct) {
            const int createTicketMaxAttempts = 3;
            const int createTicketBaseDelayMs = 800;

            for(var attempt = 1; attempt <= createTicketMaxAttempts; attempt++) {
                try {
                    var options = new CreateTicketOptions(_matchmakerQueueName, attrs);
                    return await MatchmakerService.Instance.CreateTicketAsync(players, options);
                } catch(Exception e) when(attempt < createTicketMaxAttempts) {
                    if(ct.IsCancellationRequested) return null;
                    if(IsTransientCreateTicketError(e)) {
                        var delayMs = createTicketBaseDelayMs * attempt;
                        if(Debug.isDebugBuild) {
                            DevLog.LogWarning(
                                $"[UGS Matchmaker] CreateTicketAsync transient failure (attempt {attempt}/{createTicketMaxAttempts}): {e.Message}. Retrying in {delayMs}ms.");
                        }

                        try {
                            await UniTask.Delay(delayMs, cancellationToken: ct);
                        } catch(OperationCanceledException) {
                            return null;
                        }

                        continue;
                    }

                    DevLog.LogError($"[UGS Matchmaker] CreateTicketAsync failed (terminal): {e.Message}");
                    CancelMatchmaking();
                    return null;
                } catch(Exception e) {
                    if(ct.IsCancellationRequested) return null;
                    DevLog.LogError(
                        $"[UGS Matchmaker] CreateTicketAsync failed after {createTicketMaxAttempts} attempts: {e.Message}");
                    CancelMatchmaking();
                    return null;
                }
            }

            return null;
        }

        public void SetContext(ISessionContext ctx, IMatchmakerSessionActions actions) {
            _ctx = ctx;
            _actions = actions;
        }

        /// <summary>Polls for the host-created match lobby by matchId then joins via actions. Called when matchmaker assigns this client as non-host.</summary>
        public UniTask JoinPublicMatchByIdAsync(string matchId) =>
            JoinPublicMatchByIdAsync(matchId, _ctx?.SessionLifetimeToken ?? default);

        private async UniTask JoinPublicMatchByIdAsync(string matchId, CancellationToken ct) {
            if(_ctx == null || _actions == null) return;
            await _ctx.EnsureSignedInAsync();
            if(ct.IsCancellationRequested || string.IsNullOrEmpty(matchId)) return;

            if(Debug.isDebugBuild) {
                DevLog.Log($"[SessionManager] Joining match as non-host. matchId='{matchId}'");
            }

            for(var i = 0; i < MatchmakerPollingPolicy.MatchLobbyDiscoveryMaxAttempts; i++) {
                if(Debug.isDebugBuild &&
                   (i == 0 || (i + 1) % 5 == 0 || i == MatchmakerPollingPolicy.MatchLobbyDiscoveryMaxAttempts - 1)) {
                    DevLog.Log(
                        $"[SessionManager] Polling for lobby... attempt {i + 1}/{MatchmakerPollingPolicy.MatchLobbyDiscoveryMaxAttempts}");
                }

                try {
                    var lobby = await _actions.QueryMatchLobbyByMatchIdAsync(matchId);
                    if(ct.IsCancellationRequested) return;
                    if(lobby != null) {
                        if(Debug.isDebugBuild) {
                            DevLog.Log($"[SessionManager] Found lobby! lobbyId='{lobby.Id}'. Joining...");
                        }

                        var joined = await _actions.JoinMatchLobbyByIdAsync(lobby.Id, ct);
                        if(ct.IsCancellationRequested || joined) return;
                    }
                } catch(LobbyServiceException ex) when(ex.Reason == LobbyExceptionReason.RateLimited) {
                    // Throttled; continue polling after delay.
                } catch(Exception ex) {
                    DevLog.LogError($"[SessionManager] Terminal error querying match: {ex.Message}. Aborting...");
                    break;
                }

                try {
                    var delayMs = MatchmakerPollingPolicy.ResolveDiscoveryDelayMs(i);
                    await UniTask.Delay(delayMs, cancellationToken: ct);
                } catch(OperationCanceledException) {
                    return;
                }
            }

            if(ct.IsCancellationRequested) return;
            DevLog.LogError("[SessionManager] Timed out or failed waiting for match lobby. Returning to menu...");
            await _ctx.LeaveToMainMenuAsync();
        }

        private string ResolveRequestedQuickPlayMode(string requestedMode) {
            if(string.IsNullOrEmpty(requestedMode)) {
                return _ctx.SelectedGameMode;
            }

            _ctx.ApplyRuntimeMode(requestedMode, "UgsQuickPlayRequest");
            return requestedMode;
        }

        private static int ResolveMaxPlayersForMode(string mode) {
            var resolved = resolveMaxPlayersForMode != null
                ? resolveMaxPlayersForMode(mode)
                :
                // Sensible default when no provider is registered.
                10;

            if(resolved > 0) return resolved;
            if(Debug.isDebugBuild) {
                DevLog.LogWarning(
                    $"[SessionMatchmaker] resolveMaxPlayersForMode returned {resolved} for mode '{mode}'. Clamping to 1.");
            }

            resolved = 1;

            return resolved;
        }

        private static void ResetPublicRuntimeMatchSettings(string mode) {
            resetPublicRuntimeMatchSettings?.Invoke(mode);
        }

        private static Dictionary<string, object> BuildMatchmakerTicketAttributes(string mode) {
            return new Dictionary<string, object> {
                ["modeId"] = mode,
                ["partySize"] = 1
            };
        }

        private static bool TryBuildMatchmakerPlayers(Dictionary<string, object> attrs, out string localPlayerId,
            out List<Player> players) {
            players = new List<Player>();
            localPlayerId = AuthenticationService.Instance.PlayerId;
            if(string.IsNullOrEmpty(localPlayerId)) return false;

            players.Add(new Player(localPlayerId, attrs));
            return true;
        }

        private static bool IsJoinableInProgressLobbyState(string state) {
            return string.Equals(state, "LoadingScene", StringComparison.OrdinalIgnoreCase) ||
                   string.Equals(state, "InGame", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsLobbyBackfillAllowed(Lobby lobby) {
            if(lobby?.Data == null) {
                return true;
            }

            if(lobby.Data.TryGetValue(UgsBackfillAllowedKey, out var backfillObj) == false || backfillObj == null) {
                return true;
            }

            return !string.Equals(backfillObj.Value, "false", StringComparison.OrdinalIgnoreCase);
        }

        private static bool IsPublicLobbyCandidateForJoinInProgress(Lobby lobby, string mode, int queueMaxPlayers) {
            if(lobby == null) return false;
            if(string.IsNullOrWhiteSpace(lobby.Id)) return false;
            if(lobby.Data == null) return false;

            if(!lobby.Data.TryGetValue(UgsMatchTypeKey, out var matchTypeObj) || matchTypeObj == null) {
                return false;
            }

            if(!string.Equals(matchTypeObj.Value, "Public", StringComparison.OrdinalIgnoreCase)) {
                return false;
            }

            if(!lobby.Data.TryGetValue(UgsTargetModeKey, out var modeObj) || modeObj == null) {
                return false;
            }

            if(!string.Equals(modeObj.Value, mode, StringComparison.OrdinalIgnoreCase)) {
                return false;
            }

            if(!lobby.Data.TryGetValue(UgsLobbyStateKey, out var stateObj) || stateObj == null) {
                return false;
            }

            if(!IsJoinableInProgressLobbyState(stateObj.Value)) {
                return false;
            }

            if(!IsLobbyBackfillAllowed(lobby)) {
                return false;
            }

            var currentPlayers = lobby.Players != null ? lobby.Players.Count : 0;
            var lobbyMaxPlayers = lobby.MaxPlayers > 0 ? lobby.MaxPlayers : queueMaxPlayers;
            var effectiveMaxPlayers = Mathf.Max(1, Mathf.Min(queueMaxPlayers, lobbyMaxPlayers));
            return currentPlayers < effectiveMaxPlayers;
        }

        private static string GetBackfillRejectReason(Lobby lobby, string mode, int queueMaxPlayers) {
            if(lobby == null) return "NullLobby";
            if(string.IsNullOrWhiteSpace(lobby.Id)) return "MissingLobbyId";
            if(lobby.Data == null) return "MissingData";

            if(!lobby.Data.TryGetValue(UgsMatchTypeKey, out var matchTypeObj) || matchTypeObj == null) {
                return "MissingMatchType";
            }

            if(!string.Equals(matchTypeObj.Value, "Public", StringComparison.OrdinalIgnoreCase)) {
                return "NotPublic";
            }

            if(!lobby.Data.TryGetValue(UgsTargetModeKey, out var modeObj) || modeObj == null) {
                return "MissingMode";
            }

            if(!string.Equals(modeObj.Value, mode, StringComparison.OrdinalIgnoreCase)) {
                return "ModeMismatch";
            }

            if(!lobby.Data.TryGetValue(UgsLobbyStateKey, out var stateObj) || stateObj == null) {
                return "MissingState";
            }

            if(!IsJoinableInProgressLobbyState(stateObj.Value)) {
                return "StateNotJoinable";
            }

            if(!IsLobbyBackfillAllowed(lobby)) {
                return "BackfillDisallowed";
            }

            var currentPlayers = lobby.Players != null ? lobby.Players.Count : 0;
            var lobbyMaxPlayers = lobby.MaxPlayers > 0 ? lobby.MaxPlayers : queueMaxPlayers;
            var effectiveMaxPlayers = Mathf.Max(1, Mathf.Min(queueMaxPlayers, lobbyMaxPlayers));
            return currentPlayers >= effectiveMaxPlayers ? "Full" : "";
        }

        private static int GetLobbyPlayerCount(Lobby lobby) {
            return lobby?.Players == null ? 0 : lobby.Players.Count;
        }

        private static bool ShouldEmitThrottledLog(ref float nextLogTime, float intervalSeconds) {
            var now = Time.unscaledTime;
            if(now < nextLogTime) return false;
            nextLogTime = now + intervalSeconds;
            return true;
        }

        private async UniTask<QueryResponse> QueryLobbiesForBackfillAsync(QueryLobbiesOptions options,
            string mode, string queryLabel) {
            try {
                return await LobbyService.Instance.QueryLobbiesAsync(options);
            } catch(LobbyServiceException ex) when(ex.Reason == LobbyExceptionReason.RateLimited) {
                if(ShouldEmitThrottledLog(ref _nextMatchLobbyQueryFailureLogTime, 10f)) {
                    DevLog.LogWarning(
                        $"[SessionManager] Rate limited while querying in-progress lobbies ({queryLabel}) for mode='{mode}'.");
                }

                return null;
            } catch(Exception ex) {
                if(ShouldEmitThrottledLog(ref _nextMatchLobbyQueryFailureLogTime, 10f)) {
                    DevLog.LogWarning(
                        $"[SessionManager] Failed querying in-progress lobbies ({queryLabel}) for mode='{mode}': {ex.Message}");
                }

                return null;
            }
        }

        private async UniTask<bool> TryJoinInProgressAsync(string mode, int maxPlayers, CancellationToken ct) {
            var response = await QueryBackfillLobbiesWithFallbackAsync(mode, ct);
            if(ct.IsCancellationRequested) return false;
            if(response == null) return false;
            if(response.Results == null || response.Results.Count == 0) {
                if(Debug.isDebugBuild) {
                    DevLog.Log($"[SessionManager] Backfill query returned 0 lobbies for mode='{mode}'.");
                }

                return false;
            }

            var candidates = BuildBackfillCandidates(response.Results, mode, maxPlayers);
            if(candidates.Count != 0) return await TryJoinBackfillCandidatesAsync(candidates, mode, ct);
            
            DevLog.LogWarning($"[SessionManager] Backfill: no joinable in-progress lobbies for mode='{mode}'.");
            return false;
        }

        private async UniTask<QueryResponse> QueryBackfillLobbiesWithFallbackAsync(string mode, CancellationToken ct) {
            var indexedOptions = new QueryLobbiesOptions {
                Count = 100,
                Filters = new List<QueryFilter> {
                    new(QueryFilter.FieldOptions.S2, mode, QueryFilter.OpOptions.EQ),
                    new(QueryFilter.FieldOptions.S3, "Public", QueryFilter.OpOptions.EQ)
                }
            };

            var response = await QueryLobbiesForBackfillAsync(indexedOptions, mode, "IndexedModePublic");
            if(ct.IsCancellationRequested || response == null) return null;
            if(response.Results is { Count: > 0 }) {
                return response;
            }

            if(Debug.isDebugBuild) {
                DevLog.Log(
                    $"[SessionManager] Backfill indexed query returned 0 lobbies for mode='{mode}'. Falling back to broad query.");
            }

            var fallbackOptions = new QueryLobbiesOptions { Count = 100 };
            return await QueryLobbiesForBackfillAsync(fallbackOptions, mode, "BroadFallback");
        }

        private static List<Lobby> BuildBackfillCandidates(List<Lobby> lobbies, string mode, int maxPlayers) {
            var candidates = new List<Lobby>();
            var rejectCounts = new Dictionary<string, int>(StringComparer.Ordinal);

            foreach(var lobby in lobbies) {
                if(IsPublicLobbyCandidateForJoinInProgress(lobby, mode, maxPlayers)) {
                    candidates.Add(lobby);
                    continue;
                }

                var reason = GetBackfillRejectReason(lobby, mode, maxPlayers);
                if(string.IsNullOrEmpty(reason)) reason = "Unknown";
                rejectCounts.TryAdd(reason, 0);
                rejectCounts[reason]++;
            }

            if(Debug.isDebugBuild) {
                var rejectSummary = rejectCounts.Count == 0
                    ? "none"
                    : string.Join(", ", rejectCounts);
                DevLog.Log(
                    $"[SessionManager] Backfill scan mode='{mode}' total={lobbies.Count} candidates={candidates.Count} rejects=({rejectSummary})");
            }

            candidates.Sort((a, b) => GetLobbyPlayerCount(b).CompareTo(GetLobbyPlayerCount(a)));
            return candidates;
        }

        private async UniTask<bool> TryJoinBackfillCandidatesAsync(List<Lobby> candidates, string mode, CancellationToken ct) {
            _ctx.SetFrontStatus(SessionPhase.JoiningLobby, $"Joining in-progress {mode}...");

            foreach(var lobby in candidates) {
                if(ct.IsCancellationRequested) return false;
                if(Debug.isDebugBuild) {
                    DevLog.Log(
                        $"[SessionManager] Trying in-progress join: lobbyId='{lobby.Id}' players={GetLobbyPlayerCount(lobby)}/{lobby.MaxPlayers} mode='{mode}'.");
                }

                var joined = await _actions.JoinMatchLobbyByIdAsync(lobby.Id, ct);
                if(ct.IsCancellationRequested) return false;
                if(joined) {
                    FlowLog.Emit(FlowEventIds.QueueAssigned,
                        ("queue", "InProgressBackfill"),
                        ("mode", mode),
                        ("matchId", lobby.Id));
                    return true;
                }

                if(Debug.isDebugBuild) {
                    DevLog.LogWarning(
                        $"[SessionManager] Backfill join attempt failed for lobbyId='{lobby.Id}' mode='{mode}'.");
                }
            }

            DevLog.LogWarning(
                $"[SessionManager] Backfill: exhausted {candidates.Count} candidate lobbies without joining for mode='{mode}'.");
            return false;
        }

        private static async UniTask<bool> WaitForPollingDelayAsync(int delayMs, CancellationToken ct) {
            try {
                await UniTask.Delay(delayMs, cancellationToken: ct);
                return true;
            } catch(OperationCanceledException) {
                return false;
            }
        }

        private static UniTask<bool> WaitMatchmakerPollIntervalAsync(int consecutiveFailures, CancellationToken ct) {
            var delayMs = MatchmakerPollingPolicy.ResolveTicketPollDelayMs(consecutiveFailures);
            return WaitForPollingDelayAsync(delayMs, ct);
        }

        private async UniTask<bool> TryHandleFoundMatchAssignmentAsync(string mode, int maxPlayers,
            MatchIdAssignment assign, CancellationToken ct) {
            if(string.IsNullOrEmpty(assign.MatchId)) {
                DevLog.LogError("[SessionManager] Matchmaking found but matchId is empty.");
                CancelMatchmaking();
                return false;
            }

            FlowLog.Emit(FlowEventIds.QueueAssigned,
                ("queue", _matchmakerQueueName),
                ("mode", mode),
                ("matchId", assign.MatchId));

            var results = await FetchMatchmakingResultsWithRetryAsync(assign.MatchId, ct);
            if(ct.IsCancellationRequested) return false;
            if(results == null) {
                CancelMatchmaking();
                return false;
            }

            await HandleStoredMatchmakerResultsAsync(mode, maxPlayers, assign.MatchId, results, ct);
            return false;
        }

        private async UniTask<StoredMatchmakingResults> FetchMatchmakingResultsWithRetryAsync(string matchId, CancellationToken ct) {
            const int maxAttempts = 4;
            var delayMs = 250;

            for(var attempt = 1; attempt <= maxAttempts; attempt++) {
                try {
                    return await MatchmakerService.Instance.GetMatchmakingResultsAsync(matchId);
                } catch(Exception e) when(IsTransientMatchmakingResultsNotFound(e) && attempt < maxAttempts) {
                    if(Debug.isDebugBuild) {
                        DevLog.LogWarning(
                            $"[SessionManager] Matchmaking results for matchId '{matchId}' were not yet available (attempt {attempt}/{maxAttempts}). Retrying in {delayMs}ms.");
                    }

                    try {
                        await UniTask.Delay(delayMs, cancellationToken: ct);
                    } catch(OperationCanceledException) {
                        return null;
                    }

                    delayMs = Mathf.Min(delayMs * 2, 2000);
                } catch(Exception e) {
                    DevLog.LogError($"[SessionManager] Failed to fetch matchmaking results. Exception: {e.Message}");
                    return null;
                }
            }

            DevLog.LogError(
                $"[SessionManager] Matchmaking results for matchId '{matchId}' remained unavailable after retrying.");
            return null;
        }

        private static bool IsTransientMatchmakingResultsNotFound(Exception exception) {
            return exception switch {
                null => false,
                MatchmakerServiceException matchmakerServiceException => matchmakerServiceException.Reason.ToString()
                    .IndexOf("NotFound", StringComparison.OrdinalIgnoreCase) >= 0 || matchmakerServiceException.Reason
                    .ToString()
                    .IndexOf("EntityNotFound", StringComparison.OrdinalIgnoreCase) >= 0,
                _ => exception.Message.IndexOf("404", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     exception.Message.IndexOf("Not Found", StringComparison.OrdinalIgnoreCase) >= 0 ||
                     exception.Message.IndexOf("EntityNotFound", StringComparison.OrdinalIgnoreCase) >= 0
            };
        }

        /// <summary>True if the error is transient (network, timeout, rate limit, 5xx). False if terminal (auth, bad config).</summary>
        private static bool IsTransientCreateTicketError(Exception e) {
            if(e == null) return false;
            var msg = e.Message ?? "";
            if(e is MatchmakerServiceException mse) {
                var reasonStr = mse.Reason.ToString();
                // Terminal: auth or bad request/config
                if(reasonStr.IndexOf("Unauthorized", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("Forbidden", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("BadRequest", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("NotFound", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("Invalid", StringComparison.OrdinalIgnoreCase) >= 0)
                    return false;
                // Transient: network, timeout, rate limit, server errors
                if(reasonStr.IndexOf("NetworkError", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("Timeout", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("RateLimit", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("ServiceUnavailable", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("GatewayTimeout", StringComparison.OrdinalIgnoreCase) >= 0 ||
                   reasonStr.IndexOf("InternalServerError", StringComparison.OrdinalIgnoreCase) >= 0)
                    return true;
            }

            // Fallback: treat timeout/network in message as transient
            if(msg.IndexOf("timeout", StringComparison.OrdinalIgnoreCase) >= 0 ||
               msg.IndexOf("NetworkError", StringComparison.OrdinalIgnoreCase) >= 0 ||
               msg.IndexOf("Request timeout", StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            if(msg.IndexOf("429", StringComparison.OrdinalIgnoreCase) >= 0 ||
               msg.IndexOf("RateLimit", StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            return msg.IndexOf("401", StringComparison.OrdinalIgnoreCase) < 0 &&
                   msg.IndexOf("403", StringComparison.OrdinalIgnoreCase) < 0 &&
                   msg.IndexOf("400", StringComparison.OrdinalIgnoreCase) < 0 &&
                   msg.IndexOf("404", StringComparison.OrdinalIgnoreCase) < 0;
            // Unknown: treat as transient so we retry
        }

        private async UniTask<bool> HandleMatchIdAssignmentStatusAsync(MatchIdAssignment assign, string mode,
            int maxPlayers, CancellationToken ct) {
            switch(assign.Status) {
                case MatchIdAssignment.StatusOptions.InProgress: {
                    if(Debug.isDebugBuild) {
                        DevLog.Log($"[UGS Matchmaker] Ticket '{_search.TicketId}' in progress...");
                    }

                    return await WaitMatchmakerPollIntervalAsync(0, ct);
                }
                case MatchIdAssignment.StatusOptions.Timeout:
                    DevLog.LogWarning("[SessionManager] Matchmaking timed out.");
                    CancelMatchmaking();
                    return false;
                case MatchIdAssignment.StatusOptions.Failed:
                    DevLog.LogWarning($"[SessionManager] Matchmaking failed. Message: {assign.Message}");
                    CancelMatchmaking();
                    return false;
                case MatchIdAssignment.StatusOptions.Found: {
                    if(Debug.isDebugBuild) {
                        DevLog.Log($"[UGS Matchmaker] Ticket '{_search.TicketId}' found matchId='{assign.MatchId}'");
                    }

                    return await TryHandleFoundMatchAssignmentAsync(mode, maxPlayers, assign, ct);
                }
                default:
                    throw new ArgumentOutOfRangeException();
            }
        }

        private static async UniTask DeleteMatchmakerTicketAsync(string ticketId) {
            if(string.IsNullOrEmpty(ticketId)) return;
            try {
                await MatchmakerService.Instance.DeleteTicketAsync(ticketId);
            } catch(Exception ex) {
                if(Debug.isDebugBuild) {
                    DevLog.LogWarning(
                        $"[SessionManager] Failed to delete matchmaker ticket '{ticketId}': {ex.Message}");
                }
            }
        }

        private async UniTask PollMatchmakerTicketAsync(string mode, int maxPlayers, CancellationToken ct) {
            var consecutiveFailures = 0;
            while(ct.IsCancellationRequested == false) {
                TicketStatusResponse status;
                try {
                    status = await MatchmakerService.Instance.GetTicketAsync(_search.TicketId);
                } catch(Exception e) {
                    if(ct.IsCancellationRequested) return;
                    consecutiveFailures++;
                    if(consecutiveFailures >= 3 &&
                       ShouldEmitThrottledLog(ref _nextMatchmakerPollFailureLogTime, 10f)) {
                        DevLog.LogWarning(
                            $"[SessionManager] Matchmaker poll failing repeatedly (count={consecutiveFailures}): {e.Message}");
                    }

                    if(await WaitMatchmakerPollIntervalAsync(consecutiveFailures, ct) == false) return;
                    continue;
                }

                if(ct.IsCancellationRequested) return;
                consecutiveFailures = 0;
                if(status == null) {
                    if(await WaitMatchmakerPollIntervalAsync(0, ct) == false) return;
                    continue;
                }

                if(status.Type == typeof(MatchIdAssignment)) {
                    if(status.Value is not MatchIdAssignment assign) {
                        DevLog.LogError("[SessionManager] Matchmaker returned MatchIdAssignment but value was null.");
                        CancelMatchmaking();
                        return;
                    }

                    var continuePolling = await HandleMatchIdAssignmentStatusAsync(assign, mode, maxPlayers, ct);
                    if(continuePolling) continue;
                    return;
                }

                if(Debug.isDebugBuild) {
                    var typeName = status.Type != null ? status.Type.Name : "null";
                    DevLog.Log($"[UGS Matchmaker] Ticket '{_search.TicketId}' status type='{typeName}'");
                }

                if(await WaitMatchmakerPollIntervalAsync(0, ct) == false) return;
            }
        }

        private async UniTask HandleStoredMatchmakerResultsAsync(string mode, int maxPlayers, string matchId,
            StoredMatchmakingResults results, CancellationToken ct) {
            if(results == null) {
                DevLog.LogError(
                    $"[SessionManager] Matchmaker returned null results for matchId '{matchId}'. Returning to menu.");
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            if(results.MatchProperties?.Players == null) {
                DevLog.LogError(
                    $"[SessionManager] Matchmaker results missing player data for matchId '{matchId}'. Returning to menu.");
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            var localPlayerId = AuthenticationService.Instance.PlayerId;
            if(string.IsNullOrEmpty(localPlayerId)) {
                DevLog.LogError("[SessionManager] Cannot process match assignment: local UGS player id is missing.");
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            var hostId = DetermineDeterministicHostId(results.MatchProperties.Players);
            if(string.IsNullOrEmpty(hostId)) {
                DevLog.LogError(
                    $"[SessionManager] Could not determine deterministic host for matchId '{matchId}'. Returning to menu.");
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            if(localPlayerId == hostId) {
                await RunStartPublicMatchAsHostAsync(mode, maxPlayers, matchId, results, ct);
            } else {
                await JoinPublicMatchByIdAsync(matchId, ct);
            }
        }

        /// <summary>
        /// Runs the full public match host flow: sign-in, mode, expected players, create DA session, create lobby, pre-fade, mark ready, wait for players, set lobby state, load scene.
        /// Called by SessionManager.StartPublicMatchAsHostAsync (IMatchmakerSessionActions) and from assignment handler.
        /// </summary>
        public async UniTask RunStartPublicMatchAsHostAsync(string mode, int maxPlayers, string matchId,
            StoredMatchmakingResults results, CancellationToken ct = default) {
            await _ctx.EnsureSignedInAsync();
            if(ct.IsCancellationRequested) return;
            if(Debug.isDebugBuild) {
                DevLog.Log(
                    $"[SessionManager] StartPublicMatchAsHostAsync: mode='{mode}' maxPlayers={maxPlayers} matchId='{matchId}'");
            }

            // Assignment accepted. Exit the cancelable queue before creating a live host session.
            _ctx.SetFrontStatus(SessionPhase.SynchronizingLoad, "Starting match...");
            _ctx.ApplyRuntimeMode(mode, "UgsPublicMatchHost");

            var expectedPlayerIds = BuildExpectedPlayerIds(results);
            if(expectedPlayerIds != null && Debug.isDebugBuild) {
                DevLog.Log($"[SessionManager] Expecting {expectedPlayerIds.Count} players for sync");
            }

            _ctx.SetExpectedGamePlayerCount(
                expectedPlayerIds is { Count: > 0 } ? expectedPlayerIds.Count : 1,
                "UgsPublicMatchHost");

            var sessionCode =
                await _actions.CreateDaSessionAsync(maxPlayers, false, "StartPublicMatchAsHostAsync");
            if(ct.IsCancellationRequested) return;
            if(string.IsNullOrEmpty(sessionCode)) {
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            await _actions.CreatePublicMatchLobbyAsync(mode, maxPlayers, matchId, sessionCode);
            if(ct.IsCancellationRequested) return;
            await _actions.PreFadePublicHostAsync();
            if(ct.IsCancellationRequested) return;
            await _actions.MarkHostReadyAsync();
            if(ct.IsCancellationRequested) return;

            var ready = await _actions.WaitForPlayersReadyAsync(expectedPlayerIds, 60f, "PublicMatch");
            if(ct.IsCancellationRequested) return;
            if(!ready) {
                DevLog.LogError("[SessionManager] Timed out waiting for all players. Aborting to menu...");
                await _ctx.LeaveToMainMenuAsync();
                return;
            }

            if(await _actions.TrySetMatchLobbyStateAsync("LoadingScene",
                   DataObject.VisibilityOptions.Public,
                   "StartPublicMatchAsHostAsync")) {
                if(Debug.isDebugBuild) {
                    DevLog.Log("[SessionManager] Updated lobby state to 'LoadingScene'");
                }
            }

            if(ct.IsCancellationRequested) return;
            if(!_actions.TryLoadGameplaySceneAsHost("StartPublicMatchAsHostAsync/LoadScene")) {
                await _ctx.LeaveToMainMenuAsync();
            }
        }

        private static List<string> BuildExpectedPlayerIds(StoredMatchmakingResults results) {
            if(results?.MatchProperties?.Players == null) return null;
            return results.MatchProperties.Players
                .Select(p => p != null ? p.Id : null)
                .Where(id => !string.IsNullOrEmpty(id))
                .ToList();
        }

        private static string DetermineDeterministicHostId(List<Player> players) {
            if(players == null) return "";
            if(players.Count == 0) return "";

            var best = "";
            foreach(var t in players) {
                var id = t.Id;
                if(string.IsNullOrEmpty(id)) continue;
                if(string.IsNullOrEmpty(best) || string.CompareOrdinal(id, best) < 0) {
                    best = id;
                }
            }

            return best;
        }

        private static string GetQueueNameForMode(string mode) {
            if(string.IsNullOrEmpty(mode)) return "";

            return mode switch {
                "Hopball" => "Hopball",
                "Deathmatch" => "Deathmatch",
                "KOTH" => "KOTH",
                "Gun Tag" => "Gun-Tag",
                "Team Deathmatch" => "Team-Deathmatch",
                _ => ""
            };
        }
    }
}
