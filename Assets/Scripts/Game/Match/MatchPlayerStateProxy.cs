using System;
using Network.Core;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

[assembly: System.Runtime.CompilerServices.InternalsVisibleTo("Tests.PlayMode")]

namespace Game.Match {
    internal struct MagazineState : INetworkSerializeByMemcpy, IEquatable<MagazineState> {
        internal ulong LastShotId;
        internal double LastShotReceiveTime;
        internal float LastClientShotTime;
        internal int Ammo;
        internal int AcceptedClaimsForLastShot;
        internal bool Initialized;

        public bool Equals(MagazineState other) =>
            Initialized == other.Initialized && Ammo == other.Ammo && LastShotId == other.LastShotId &&
            LastShotReceiveTime.Equals(other.LastShotReceiveTime) && LastClientShotTime.Equals(other.LastClientShotTime) &&
            AcceptedClaimsForLastShot == other.AcceptedClaimsForLastShot;
    }

    // Replicate transitions, not ticks. Server timestamps also survive a session owner change.
    public struct TagClock : INetworkSerializeByMemcpy {
        private long _bankedMs;
        private long _sinceMs;
        private bool _running;

        public long Elapsed(long nowMs) => _bankedMs + (_running ? Math.Max(0L, nowMs - _sinceMs) : 0L);

        public TagClock SetRunning(bool running, long nowMs) => new() {
            _bankedMs = Elapsed(nowMs), _sinceMs = nowMs, _running = running
        };

        public TagClock Adjust(int seconds, long nowMs) => new() {
            _bankedMs = Math.Max(0L, Elapsed(nowMs) + 1000L * seconds), _sinceMs = nowMs, _running = _running
        };
    }

    [DisallowMultipleComponent]
    public class MatchPlayerStateProxy : NetworkBehaviour {
        // Indexed by the same weapon catalog as equippedWeaponIndex. Unused slots
        // have no entry yet and start with a full magazine.
        internal NetworkList<MagazineState> Magazines;
        internal readonly NetworkVariable<int> ReloadWeaponIndex = new(-1);
        internal readonly NetworkVariable<double> PullOutUntil = new();

        private void Awake() {
            Magazines = new NetworkList<MagazineState>();
        }

        internal MagazineState ReadMagazine(int index, int capacity) {
            if(index >= 0 && index < Magazines.Count && Magazines[index].Initialized) return Magazines[index];
            return new MagazineState { Initialized = true, Ammo = capacity };
        }

        internal void WriteMagazine(int index, MagazineState value) {
            if(index < 0 || !HasAuthority || !Magazines.CanClientWrite(NetworkManager.LocalClientId)) return;
            for(var i = Magazines.Count; i < index; i++) Magazines.Add(default);
            if(Magazines.Count == index) Magazines.Add(value);
            else if(!Magazines[index].Equals(value)) Magazines[index] = value;
        }

        public static event Action<ulong, MatchPlayerStateProxy> StateRegistered;
        public static event Action<ulong, MatchPlayerStateProxy> StateUnregistered;

        private static readonly System.Collections.Generic.Dictionary<ulong, MatchPlayerStateProxy> StateByClientId =
            new();

        public static bool TryGetForPlayer(ulong playerClientId, out MatchPlayerStateProxy proxy) {
            return StateByClientId.TryGetValue(playerClientId, out proxy) && proxy != null;
        }

        public static MatchPlayerStateProxy GetForPlayer(ulong playerClientId) {
            TryGetForPlayer(playerClientId, out var proxy);
            return proxy;
        }

        public static System.Collections.Generic.IReadOnlyList<MatchPlayerStateProxy> GetAllStates() {
            return new System.Collections.Generic.List<MatchPlayerStateProxy>(StateByClientId.Values);
        }

        public NetworkVariable<ulong> representedClientId = new(ulong.MaxValue);

        public NetworkVariable<float> netHealth = new(100f);

        public NetworkVariable<bool> netIsDead = new();

        public NetworkVariable<int> kills = new();

        public NetworkVariable<int> deaths = new();

        public NetworkVariable<int> assists = new();

        public NetworkVariable<float> damageDealt = new();

        public NetworkVariable<int> equippedWeaponIndex = new(-1);

        public NetworkVariable<ulong> steamId = new();

        // A late observer can have a different baseline than the writer. NGO's default
        // FixedString delta omits unchanged bytes, even when explicitly marked dirty.
        private sealed class ProfileString<T> : NetworkVariable<T> where T : unmanaged, IEquatable<T> {
            public ProfileString(T initial) : base(initial) { }

            public override void WriteDelta(FastBufferWriter writer) => WriteField(writer);

            public override void ReadDelta(FastBufferReader reader, bool keepDirtyDelta) {
                var previous = Value;
                ReadField(reader);
                if(keepDirtyDelta) SetDirty(true);
                if(!previous.Equals(Value)) OnValueChanged?.Invoke(previous, Value);
            }
        }

        public readonly NetworkVariable<FixedString128Bytes> ugsId = new ProfileString<FixedString128Bytes>("");
        public readonly NetworkVariable<FixedString64Bytes> playerName = new ProfileString<FixedString64Bytes>("Player");

        public NetworkVariable<float> averageVelocity = new();

        public NetworkVariable<int> pingMs = new();

        public NetworkVariable<float> replicatedDamageMultiplier = new(1f);

        public NetworkVariable<int> tags = new();
        public NetworkVariable<int> hillPoints = new();

        public NetworkVariable<int> tagged = new();

        internal readonly NetworkVariable<TagClock> TagTime = new();
        internal long ServerMilliseconds => (long)Math.Round(NetworkManager.ServerTime.Time * 1000d);
        public long TaggedMilliseconds => TagTime.Value.Elapsed(ServerMilliseconds);

        public NetworkVariable<bool> isTagged = new();
        public NetworkVariable<int> teamId = new((int)SpawnPoint.Team.None);

        internal bool TryAssignTeam(SpawnPoint.Team team) {
            if(!HasAuthority || team is not (SpawnPoint.Team.TeamA or SpawnPoint.Team.TeamB)) return false;
            teamId.Value = (int)team;
            return true;
        }

        private bool _sessionOwnerCallbacksRegistered;
        private int _spawnGeneration;
        private bool _identityRefreshPending;

        [Rpc(SendTo.Owner, InvokePermission = RpcInvokePermission.Everyone)]
        private void RequestIdentityRefreshRpc() {
            if(!IsSpawned || !HasAuthority || NetworkManager.ShutdownInProgress || _identityRefreshPending) return;
            _identityRefreshPending = true;
            StartCoroutine(RepublishIdentity(_spawnGeneration));
        }

        private System.Collections.IEnumerator RepublishIdentity(int generation) {
            yield return new WaitForSecondsRealtime(0.15f);
            if(generation != _spawnGeneration) yield break;
            _identityRefreshPending = false;
            if(!IsSpawned || !HasAuthority || NetworkManager.ShutdownInProgress) yield break;
            steamId.SetDirty(true);
            ugsId.SetDirty(true);
            playerName.SetDirty(true);
        }

        private System.Collections.IEnumerator VerifyIdentity(int generation) {
            yield return null;
            while(generation == _spawnGeneration && IsSpawned && !NetworkManager.ShutdownInProgress &&
                  !NetworkManager.IsConnectedClient) yield return null;
            for(var attempt = 0; attempt < 3; attempt++) {
                if(generation != _spawnGeneration || !IsSpawned || HasAuthority || NetworkManager.ShutdownInProgress ||
                   ugsId.Value.Length > 0) yield break;
                RequestIdentityRefreshRpc();
                yield return new WaitForSecondsRealtime(1f);
            }
            if(generation == _spawnGeneration && IsSpawned && ugsId.Value.Length == 0 && Debug.isDebugBuild)
                Diagnostics.DevLog.LogWarning($"[MatchState] Missing identity after refresh local={NetworkManager.LocalClientId} player={RepresentedClientId} object={NetworkObjectId}");
        }

        private ulong _registeredClientId = ulong.MaxValue;

        public ulong RepresentedClientId => representedClientId.Value;

        public void InitializeBeforeSpawn(ulong playerClientId) {
            representedClientId.Reset(playerClientId);
            netHealth.Reset(100f);
            netIsDead.Reset(false);
            kills.Reset(0);
            deaths.Reset(0);
            assists.Reset(0);
            damageDealt.Reset(0f);
            equippedWeaponIndex.Reset(-1);
            ReloadWeaponIndex.Reset(-1);
            PullOutUntil.Reset(0d);
            steamId.Reset(0);
            ugsId.Reset(default);
            playerName.Reset("Player");
            averageVelocity.Reset(0f);
            pingMs.Reset(0);
            replicatedDamageMultiplier.Reset(1f);
            tags.Reset(0);
            hillPoints.Reset(0);
            tagged.Reset(0);
            TagTime.Reset(default);
            isTagged.Reset(false);
            teamId.Reset((int)SpawnPoint.Team.None);
        }

        public override void OnNetworkSpawn() {
            base.OnNetworkSpawn();

            representedClientId.OnValueChanged += OnRepresentedClientIdChanged;
            RegisterSessionOwnerCallbacks();
            NetworkAuthority.TryConfigureSessionOwnerObject(this);
            TryRegisterLocalState();
            if(!HasAuthority) StartCoroutine(VerifyIdentity(_spawnGeneration));
        }

        public override void OnNetworkDespawn() {
            ++_spawnGeneration;
            _identityRefreshPending = false;
            base.OnNetworkDespawn();
            representedClientId.OnValueChanged -= OnRepresentedClientIdChanged;
            UnregisterLocalState(_registeredClientId);
            UnregisterSessionOwnerCallbacks();
        }

        public override void OnDestroy() {
            base.OnDestroy();
            UnregisterLocalState(_registeredClientId);
            UnregisterSessionOwnerCallbacks();
        }

        private void RegisterSessionOwnerCallbacks() {
            if(_sessionOwnerCallbacksRegistered || NetworkManager == null) {
                return;
            }

            NetworkManager.OnSessionOwnerPromoted += OnSessionOwnerPromoted;
            _sessionOwnerCallbacksRegistered = true;
        }

        private void UnregisterSessionOwnerCallbacks() {
            if(!_sessionOwnerCallbacksRegistered || NetworkManager == null) {
                return;
            }

            NetworkManager.OnSessionOwnerPromoted -= OnSessionOwnerPromoted;
            _sessionOwnerCallbacksRegistered = false;
        }

        private void OnSessionOwnerPromoted(ulong _) {
            if(NetworkAuthority.HasGlobalAuthority(this)) {
                NetworkAuthority.TryConfigureSessionOwnerObject(this);
            }
        }

        private void OnRepresentedClientIdChanged(ulong previousClientId, ulong newClientId) {
            UnregisterLocalState(previousClientId);
            TryRegisterLocalState();
        }

        private void TryRegisterLocalState() {
            var playerClientId = representedClientId.Value;
            if(playerClientId == ulong.MaxValue) {
                return;
            }

            if(Debug.isDebugBuild) {
                if(StateByClientId.TryGetValue(playerClientId, out var prior) && prior != null && prior != this) {
                    Diagnostics.DevLog.LogWarning($"[MatchState] duplicate player={playerClientId} old={prior.NetworkObjectId} new={NetworkObjectId}");
                }
                Diagnostics.DevLog.Log($"[MatchState] bind local={NetworkManager.LocalClientId} player={playerClientId} object={NetworkObjectId} owner={OwnerClientId}");
            }
            StateByClientId[playerClientId] = this;
            _registeredClientId = playerClientId;
            StateRegistered?.Invoke(playerClientId, this);
        }

        private void UnregisterLocalState(ulong playerClientId) {
            if(playerClientId == ulong.MaxValue) {
                return;
            }

            if(StateByClientId.TryGetValue(playerClientId, out var current) && current == this) {
                StateByClientId.Remove(playerClientId);
                StateUnregistered?.Invoke(playerClientId, this);
            }

            if(_registeredClientId == playerClientId) {
                _registeredClientId = ulong.MaxValue;
            }
        }
    }
}
