using System.Linq;
using Diagnostics;
using Network.Core;
using Network.Session;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

namespace Game.Match {
    [DisallowMultipleComponent]
    public class MatchPlayerStateAuthority : NetworkBehaviour {
        public static MatchPlayerStateAuthority Instance { get; private set; }

        [SerializeField] private MatchPlayerStateProxy playerStatePrefab;

        private bool _callbacksRegistered;

        private void Awake() {
            if(Instance != null && Instance != this) {
                Destroy(gameObject);
                return;
            }

            Instance = this;
        }

        public override void OnNetworkSpawn() {
            base.OnNetworkSpawn();
            NetworkAuthority.TryConfigureSessionOwnerObject(this);
            RegisterCallbacks();

            if(NetworkAuthority.HasGlobalAuthority(this)) {
                EnsureAllPlayerStates();
            }
        }

        public override void OnNetworkDespawn() {
            base.OnNetworkDespawn();
            UnregisterCallbacks();
        }

        public override void OnDestroy() {
            base.OnDestroy();
            UnregisterCallbacks();
            if(Instance == this) {
                Instance = null;
            }
        }

        private MatchPlayerStateProxy EnsurePlayerState(ulong playerClientId) {
            if(MatchPlayerStateProxy.TryGetForPlayer(playerClientId, out var existing)) {
                if(existing != null && existing.NetworkObject != null && existing.NetworkObject.IsSpawned) {
                    return existing;
                }
            }

            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return existing;
            }

            if(playerStatePrefab == null) {
                DevLog.LogError("[MatchPlayerStateAuthority] Player state prefab is not assigned.", this);
                return null;
            }

            var instance = Instantiate(playerStatePrefab);
            instance.name = $"PlayerState_{playerClientId}";
            // Observers must receive the player ID in the spawn snapshot, even if
            // their first state delta is delayed or ownership changes immediately.
            instance.InitializeBeforeSpawn(playerClientId);
            instance.NetworkObject.DontDestroyWithOwner = true;
            instance.NetworkObject.Spawn();
            NetworkAuthority.TryConfigureSessionOwnerObject(instance);
            EnsureVisibleToAllClients(instance.NetworkObject);
            return instance;
        }

        /// <summary>Applies submitted identity for a player on the authority.</summary>
        private void ApplyIdentityForPlayer(ulong playerClientId, ulong submittedSteamId,
            FixedString128Bytes submittedUgsId, FixedString64Bytes submittedPlayerName) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            var state = EnsurePlayerState(playerClientId);
            if(state == null) {
                return;
            }

            var resolvedSteamId = submittedSteamId;
            var resolvedUgsId = submittedUgsId.ToString();
            var sessionManager = SessionManager.Instance;
            if(sessionManager != null &&
               !string.IsNullOrWhiteSpace(resolvedUgsId) &&
               sessionManager.TryResolveDaPlayerMetadata(resolvedUgsId, out _,
                   out var authoritativeSteamId) &&
               authoritativeSteamId != 0) {
                resolvedSteamId = authoritativeSteamId;
            }

            state.steamId.Value = resolvedSteamId;
            state.ugsId.Value = submittedUgsId;

            var displayName = submittedPlayerName.ToString().Trim();
            if(string.IsNullOrWhiteSpace(displayName)) {
                displayName = "Player";
            }

            state.playerName.Value = new FixedString64Bytes(displayName);
        }

        private void ApplyTeamForPlayer(ulong playerClientId, int submittedTeamId) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            if(!IsValidSubmittedTeamId(submittedTeamId)) {
                DevLog.LogWarning(
                    $"[MatchPlayerStateAuthority] Rejected invalid team sync '{submittedTeamId}' for client {playerClientId}.");
                return;
            }

            var state = EnsurePlayerState(playerClientId);
            if(state == null) {
                return;
            }

            state.teamId.Value = submittedTeamId;
        }

        private void RegisterCallbacks() {
            if(_callbacksRegistered || NetworkManager == null) {
                return;
            }

            NetworkManager.OnClientConnectedCallback += OnClientConnected;
            NetworkManager.OnClientDisconnectCallback += OnClientDisconnected;
            NetworkManager.OnSessionOwnerPromoted += OnSessionOwnerPromoted;
            _callbacksRegistered = true;
        }

        private void UnregisterCallbacks() {
            if(!_callbacksRegistered || NetworkManager == null) {
                return;
            }

            NetworkManager.OnClientConnectedCallback -= OnClientConnected;
            NetworkManager.OnClientDisconnectCallback -= OnClientDisconnected;
            NetworkManager.OnSessionOwnerPromoted -= OnSessionOwnerPromoted;
            _callbacksRegistered = false;
        }

        private void OnClientConnected(ulong clientId) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            EnsurePlayerState(clientId);
            foreach(var state in MatchPlayerStateProxy.GetAllStates()) {
                if(state != null && state.IsSpawned && state.HasAuthority &&
                   NetworkAuthority.NeedsExplicitVisibility(state.NetworkObject, NetworkManager) &&
                   !state.NetworkObject.IsNetworkVisibleTo(clientId)) state.NetworkObject.NetworkShow(clientId);
            }
        }

        private void OnClientDisconnected(ulong clientId) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            var state = MatchPlayerStateProxy.GetForPlayer(clientId);
            if(state == null || state.NetworkObject == null || !state.NetworkObject.IsSpawned) {
                return;
            }

            state.NetworkObject.Despawn();
        }

        private void OnSessionOwnerPromoted(ulong _) {
            if(NetworkManager == null || NetworkManager.ShutdownInProgress) return;
            if(NetworkAuthority.HasGlobalAuthority(this)) NetworkAuthority.TryConfigureSessionOwnerObject(this);
            StartCoroutine(ReconcileAfterPromotion());
        }

        private System.Collections.IEnumerator ReconcileAfterPromotion() {
            // Let NGO finish transferring the proxy objects and updating its roster.
            yield return null;
            if(!IsSpawned || NetworkManager == null || !NetworkManager.IsListening || NetworkManager.ShutdownInProgress) yield break;
            if(Debug.isDebugBuild) {
                foreach(var id in NetworkManager.ConnectedClientsIds) {
                    var proxy = MatchPlayerStateProxy.GetForPlayer(id);
                    var detail = proxy == null ? "missing" :
                        $"object={proxy.NetworkObjectId} owner={proxy.OwnerClientId} identity={proxy.ugsId.Value.Length > 0} slot={proxy.equippedWeaponIndex.Value} tagged={proxy.isTagged.Value} ms={proxy.TaggedMilliseconds}";
                    DevLog.Log($"[MatchState] promotion local={NetworkManager.LocalClientId} player={id} {detail}");
                }
            }
            if(!NetworkAuthority.HasGlobalAuthority(this)) yield break;
            // The old authority may have left before its disconnect callback could run.
            foreach(var state in MatchPlayerStateProxy.GetAllStates()) {
                if(state == null || !state.IsSpawned ||
                   NetworkManager.ConnectedClientsIds.Contains(state.RepresentedClientId)) continue;
                NetworkAuthority.TryConfigureSessionOwnerObject(state);
                if(state.HasAuthority) state.NetworkObject.Despawn();
            }
            EnsureAllPlayerStates();
            foreach(var state in MatchPlayerStateProxy.GetAllStates()) {
                if(state != null && state.IsSpawned && state.HasAuthority) EnsureVisibleToAllClients(state.NetworkObject);
            }
        }

        /// <summary>Ensures a networked state exists for all connected players.</summary>
        private void EnsureAllPlayerStates() {
            if(NetworkManager == null) {
                return;
            }

            foreach(var clientId in NetworkManager.ConnectedClientsIds) {
                EnsurePlayerState(clientId);
            }
        }

        private void EnsureVisibleToAllClients(NetworkObject networkObject) {
            if(!NetworkAuthority.NeedsExplicitVisibility(networkObject, NetworkManager)) return;

            foreach(var clientId in NetworkManager.ConnectedClientsIds) {
                if(networkObject.IsNetworkVisibleTo(clientId)) {
                    continue;
                }

                networkObject.NetworkShow(clientId);
            }
        }

        /// <summary>Server RPC: submit identity (Steam/UGS/name) for sync to server state.</summary>
        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        public void RequestIdentitySyncServerRpc(NetworkObjectReference playerRef, ulong submittedSteamId,
            FixedString128Bytes submittedUgsId, FixedString64Bytes submittedPlayerName, RpcParams rpcParams = default) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            var senderClientId = rpcParams.Receive.SenderClientId;
            if(!playerRef.TryGet(out var playerObject) || playerObject == null) {
                return;
            }

            if(playerObject.OwnerClientId != senderClientId) {
                return;
            }

            ApplyIdentityForPlayer(playerObject.OwnerClientId, submittedSteamId, submittedUgsId,
                submittedPlayerName);
        }

        [Rpc(SendTo.Server, InvokePermission = RpcInvokePermission.Everyone)]
        public void RequestTeamSyncServerRpc(NetworkObjectReference playerRef, int submittedTeamId,
            RpcParams rpcParams = default) {
            if(!NetworkAuthority.HasGlobalAuthority(this)) {
                return;
            }

            var senderClientId = rpcParams.Receive.SenderClientId;
            if(!playerRef.TryGet(out var playerObject) || playerObject == null) {
                return;
            }

            if(playerObject.OwnerClientId != senderClientId) {
                return;
            }

            ApplyTeamForPlayer(playerObject.OwnerClientId, submittedTeamId);
        }

        private static bool IsValidSubmittedTeamId(int submittedTeamId) {
            return System.Enum.IsDefined(typeof(SpawnPoint.Team), submittedTeamId);
        }
    }
}
