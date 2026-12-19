#if UNITY_EDITOR
using System;
using Cysharp.Threading.Tasks;
using Network.Contracts;
using Network.Core;
using Unity.Netcode;
using Unity.Services.Authentication;
using Unity.Services.Lobbies;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using SessionManager = Network.Session.SessionManager;

namespace Game.Match {
    // Lives in each Editor's Game view, including MPPM windows with no normal Editor menus.
    public sealed class MatchPlaytestTools : MonoBehaviour {
        private static MatchPlaytestTools _instance;
        private PlaytestPartyInvite _invite;
        private bool _visible;
        private bool _busy;
        private float _nextPoll;
        private float _expires;
        private string _status;
        private string _invitedLobby;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void StartTools() {
            if(_instance != null) return;
            var go = new GameObject(nameof(MatchPlaytestTools));
            DontDestroyOnLoad(go);
            go.AddComponent<MatchPlaytestTools>();
        }

        [UnityEditor.MenuItem("Tools/HOP/Toggle Playtest Controls")]
        private static void Toggle() {
            if(_instance != null) _instance._visible = !_instance._visible;
            else Debug.Log("[HOP Playtest] Enter Play Mode first.");
        }

        private void OnEnable() {
            // The Editor can reload assemblies while a play session is running.
            _instance = this;
            _invite ??= new PlaytestPartyInvite(Application.dataPath, DateTime.UtcNow);
        }

        private void OnDisable() {
            _invite?.Dispose();
            _invite = null;
            if(_instance == this) _instance = null;
        }

        private static bool AtMenu(ISessionContext session) =>
            session != null && !session.IsLeaving && !session.IsShuttingDown &&
            !session.IsEditorPlayModeExitInProgress && !session.IsInGameplay &&
            session.UgsMatchLobby == null && session.Phase is SessionPhase.Menu or SessionPhase.LobbyReady &&
            SceneManager.GetSceneByName("MainMenu").isLoaded;

        private void Update() {
            var keyboard = Application.isFocused ? Keyboard.current : null;
            if(keyboard != null && keyboard.f8Key.wasPressedThisFrame) Toggle();
            if(_visible && keyboard != null) {
                if(keyboard.f9Key.wasPressedThisFrame) InviteClones();
                if(keyboard.f6Key.wasPressedThisFrame) MatchTimerManager.Instance?.SetPlaytestTimeRemaining();
                if(keyboard.f7Key.wasPressedThisFrame) MatchTimerManager.Instance?.EndPlaytestMatch();
            }

            if(Time.realtimeSinceStartup < _nextPoll || _busy) return;
            _nextPoll = Time.realtimeSinceStartup + 0.5f;
            if(!_invite.IsClone && !_invite.Publishing) return;
            var manager = SessionManager.TryGetInstance();
            ISessionContext session = manager;
            if(_invite.Publishing) {
                if(!AtMenu(session) || session.UgsPartyLobby?.Id != _invitedLobby ||
                   Time.realtimeSinceStartup >= _expires) {
                    _invite.Dispose();
                    _status = null;
                }
                return;
            }

            if(!AtMenu(session) || session.IsSessionBusy) return;
            try {
                var code = _invite.Take(DateTime.UtcNow);
                if(!string.IsNullOrEmpty(code)) JoinAsync(manager, code).Forget();
            } catch(Exception ex) {
                ReportFailure(ex);
                _nextPoll = Time.realtimeSinceStartup + 30f;
            }
        }

        private void InviteClones() {
            var manager = SessionManager.TryGetInstance();
            if(_busy || _invite.IsClone || !AtMenu(manager)) return;
            PublishAsync(manager).Forget();
        }

        private async UniTask PublishAsync(SessionManager manager) {
            ISessionContext session = manager;
            if(!session.TryBeginSessionOperation("Invite MPPM players")) return;
            _busy = true;
            _status = "Preparing party...";
            try {
                if(!manager.HasPartyLobby) await manager.CreatePartyLobbyAsync(10, true);
                if(this == null || !isActiveAndEnabled || manager == null || !AtMenu(session)) return;
                var lobby = session.UgsPartyLobby;
                if(lobby == null || lobby.HostId != AuthenticationService.Instance.PlayerId || string.IsNullOrEmpty(lobby.LobbyCode)) {
                    _status = "The main Editor must lead a UGS party.";
                    return;
                }

                _invite.Publish(lobby.LobbyCode, DateTime.UtcNow);
                _invitedLobby = lobby.Id;
                _expires = Time.realtimeSinceStartup + 30f;
                _status = "Invited idle clones. Check party count before starting.";
            } catch(Exception ex) {
                ReportFailure(ex);
            } finally {
                session.EndSessionOperation();
                _busy = false;
            }
        }

        private async UniTask JoinAsync(SessionManager manager, string code) {
            ISessionContext session = manager;
            var old = session.UgsPartyLobby;
            if(old?.LobbyCode == code) {
                _visible = true;
                _status = "Already in the main Editor's party.";
                return;
            }
            _visible = true;
            if(manager.HasRealPartyMembers || (old != null && old.HostId != AuthenticationService.Instance.PlayerId)) {
                _status = "Already in another party. Leave it first.";
                return;
            }
            if(!session.TryBeginSessionOperation("Join MPPM party")) return;
            _busy = true;
            _status = "Joining main Editor's party...";
            try {
                await ((ISteamSessionActions)manager).JoinPartyLobbyByCodeAsync(code);
                if(this == null || manager == null || session.IsShuttingDown) return;
                session.NotifyPartyStateChanged();
                _status = "Joined. Start Private Match in the main Editor.";

                // The menu auto-creates solo parties. Leave the old one only after switching.
                if(old != null && session.UgsPartyLobby != null && old.Id != session.UgsPartyLobby.Id) {
                    try {
                        await LobbyService.Instance.RemovePlayerAsync(old.Id, AuthenticationService.Instance.PlayerId);
                    } catch(Exception ex) {
                        Debug.LogWarning($"[HOP Playtest] Joined, but old solo lobby cleanup failed ({ex.GetType().Name}).");
                    }
                }
            } catch(Exception ex) {
                ReportFailure(ex);
            } finally {
                session.EndSessionOperation();
                _busy = false;
            }
        }

        private void ReportFailure(Exception ex) {
            var reason = ex.GetType().Name;
            _status = $"Party action failed ({reason}). Invite again.";
            Debug.LogWarning($"[HOP Playtest] {_status}");
        }

        private void OnGUI() {
            if(!_visible) return;
            var manager = SessionManager.TryGetInstance();
            var net = NetworkManager.Singleton;
            var timer = MatchTimerManager.Instance;
            var inMenu = AtMenu(manager);
            var width = Mathf.Min(368f, Screen.width - 16f);
            GUI.depth = -100;
            GUILayout.BeginArea(new Rect(8, 8, width, 112), GUI.skin.box);
            GUILayout.Label($"HOP   /   {(_invite.IsClone ? "MPPM clone" : "Main Editor")}     F8  Hide");
            if(net != null && net.IsListening && net.IsConnectedClient) {
                var owner = net.DistributedAuthorityMode ? net.CurrentSessionOwner : NetworkManager.ServerClientId;
                var role = NetworkAuthority.HasGlobalAuthority(net) ? "Authority" : "Client";
                GUILayout.Label($"Client ID {net.LocalClientId}   Owner ID {owner}   {role}   {timer?.CurrentState}");
            } else {
                GUILayout.Label($"UGS party: {(manager != null && manager.HasPartyLobby ? manager.CurrentPartySize : 0)}     {((ISessionContext)manager)?.Phase}");
            }

            using(new UnityEditor.EditorGUI.DisabledScope(_busy)) {
                if(inMenu) {
                    if(!_invite.IsClone && GUILayout.Button("F9   Invite MPPM players")) InviteClones();
                    GUILayout.Label(_status ?? "Start Private Match once everyone has joined.");
                } else {
                    using(new UnityEditor.EditorGUI.DisabledScope(timer == null || !timer.CanControlPlaytest)) {
                        GUILayout.BeginHorizontal();
                        if(GUILayout.Button("F6   Set 10 seconds")) timer.SetPlaytestTimeRemaining();
                        if(GUILayout.Button("F7   End match")) timer.EndPlaytestMatch();
                        GUILayout.EndHorizontal();
                    }
                }
            }
            GUILayout.EndArea();
        }
    }
}
#endif
