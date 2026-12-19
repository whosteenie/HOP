using System.Collections;
using Game.Match;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

namespace Game.Player.Core {
    internal sealed class PlayerNetworkState {
        private readonly PlayerController _player;
        private MatchPlayerStateProxy _cachedPlayerState;
        private MatchPlayerStateProxy _boundPlayerState;
        private Coroutine _identitySyncRoutine;
        private ulong _steamId;
        private string _ugsId;
        private string _displayName;

        public PlayerNetworkState(PlayerController player) {
            _player = player;
        }

        public MatchPlayerStateProxy PlayerState => ResolvePlayerState();

        public void Subscribe() {
            MatchPlayerStateProxy.StateRegistered -= OnPlayerStateRegistered;
            MatchPlayerStateProxy.StateRegistered += OnPlayerStateRegistered;
            MatchPlayerStateProxy.StateUnregistered -= OnPlayerStateUnregistered;
            MatchPlayerStateProxy.StateUnregistered += OnPlayerStateUnregistered;
            TryBindStateSubscriptions();
        }

        public void Unsubscribe() {
            MatchPlayerStateProxy.StateRegistered -= OnPlayerStateRegistered;
            MatchPlayerStateProxy.StateUnregistered -= OnPlayerStateUnregistered;
            UnbindStateSubscriptions();
        }

        public MatchPlayerStateProxy ResolvePlayerState() {
            if(_cachedPlayerState != null &&
               _cachedPlayerState.RepresentedClientId == _player.OwnerClientId &&
               _cachedPlayerState.NetworkObject != null &&
               _cachedPlayerState.NetworkObject.IsSpawned) {
                return _cachedPlayerState;
            }

            _cachedPlayerState = MatchPlayerStateProxy.GetForPlayer(_player.OwnerClientId);
            return _cachedPlayerState;
        }

        private void OnPlayerStateRegistered(ulong playerClientId, MatchPlayerStateProxy proxy) {
            if(playerClientId != _player.OwnerClientId) return;
            _cachedPlayerState = proxy;
            TryBindStateSubscriptions();
            if(_player.IsOwner && _displayName != null && _identitySyncRoutine == null) {
                BeginIdentitySync(_steamId, _ugsId, _displayName);
            }
        }

        private void OnPlayerStateUnregistered(ulong playerClientId, MatchPlayerStateProxy proxy) {
            if(playerClientId != _player.OwnerClientId) return;

            if(_boundPlayerState == proxy) {
                UnbindStateSubscriptions();
            }

            if(_cachedPlayerState == proxy) {
                _cachedPlayerState = null;
            }
        }

        public void TryBindStateSubscriptions() {
            var playerState = ResolvePlayerState();
            if(playerState == null || _boundPlayerState == playerState) return;

            UnbindStateSubscriptions();
            playerState.netHealth.OnValueChanged -= _player.HandleResolvedHealthChanged;
            playerState.netHealth.OnValueChanged += _player.HandleResolvedHealthChanged;
            playerState.netIsDead.OnValueChanged -= _player.HandleResolvedDeathChanged;
            playerState.netIsDead.OnValueChanged += _player.HandleResolvedDeathChanged;
            _boundPlayerState = playerState;

            // Push the current snapshot immediately so owner HUD/state stays correct even if no value
            // changes fire after rebinding during scene/menu transitions.
            _player.HandleResolvedHealthChanged(playerState.netHealth.Value, playerState.netHealth.Value);
        }

        private void UnbindStateSubscriptions() {
            if(_boundPlayerState == null) return;
            _boundPlayerState.netHealth.OnValueChanged -= _player.HandleResolvedHealthChanged;
            _boundPlayerState.netIsDead.OnValueChanged -= _player.HandleResolvedDeathChanged;
            _boundPlayerState = null;
        }

        public void BeginIdentitySync(ulong localSteamId, string ugsPlayerId, string playerDisplayName) {
            CancelPendingIdentitySync();
            _steamId = localSteamId;
            _ugsId = ugsPlayerId ?? string.Empty;
            _displayName = string.IsNullOrWhiteSpace(playerDisplayName) ? "Player" : playerDisplayName.Trim();
            _identitySyncRoutine = _player.StartCoroutine(SendIdentityWhenAuthorityReady());
        }

        public void CancelPendingIdentitySync() {
            if(_identitySyncRoutine == null) return;
            _player.StopCoroutine(_identitySyncRoutine);
            _identitySyncRoutine = null;
        }

        private IEnumerator SendIdentityWhenAuthorityReady() {
            // Allow the spawn snapshot and local player object to finish registering.
            yield return null;
            var id = new FixedString128Bytes(_ugsId);
            var name = new FixedString64Bytes(_displayName);
            var attempts = 0;
            var deadline = Time.realtimeSinceStartup + 15f;
            while(_player != null && _player.IsSpawned && _player.IsOwner &&
                  _player.NetworkManager != null && !_player.NetworkManager.ShutdownInProgress) {
                var state = ResolvePlayerState();
                if(state != null && state.ugsId.Value.Equals(id) && state.playerName.Value.Equals(name) &&
                   (_steamId == 0 || state.steamId.Value != 0)) break;

                if(attempts >= 4 || Time.realtimeSinceStartup >= deadline) {
                    Diagnostics.DevLog.LogWarning($"[MatchState] identity not confirmed player={_player.OwnerClientId} proxy={state != null}");
                    break;
                }
                var authority = MatchPlayerStateAuthority.Instance;
                if(authority != null && authority.IsSpawned) {
                    authority.RequestIdentitySyncServerRpc(new NetworkObjectReference(_player.NetworkObject),
                        _steamId, id, name);
                    attempts++;
                }
                yield return new WaitForSecondsRealtime(authority == null ? 0.25f : 1f);
            }

            _identitySyncRoutine = null;
        }
    }
}
