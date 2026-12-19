using System.Collections;
using Cysharp.Threading.Tasks;
using Diagnostics;
using Events;
using Game.Match;
using Game.Player.Contracts;
using Game.Weapon.Contracts;
using Game.Weapon.Manager;
using Network.Components;
using Network.Core;
using Unity.Cinemachine;
using Unity.Netcode;
using UnityEngine;

namespace Game.Player.Combat {
    /// <summary>
    /// Handles health, damage, death, and respawn logic for the player.
    /// </summary>
    [DefaultExecutionOrder(-90)] // Initialize after PlayerController
    public class PlayerCombatController : NetworkBehaviour {
        private bool HasCombatAuthority => NetworkAuthority.HasGlobalAuthority(this);

        [Header("References")]
        [HideInInspector, SerializeField] private MonoBehaviour playerContextSource;

        private IPlayerCombatContext _playerContext;

        private PlayerTagController _tagController;
        private PlayerRagdoll _playerRagdoll;
        private DeathCameraController _deathCameraController;
        private WeaponManager _weaponManager;
        private CharacterController _characterController;
        private ClientNetworkTransform _clientNetworkTransform;
        private Transform _playerTransform;
        private GameObject _playerModelRoot;
        private Transform _worldWeaponSocket;
        private Animator _playerAnimator;
        private CinemachineCamera _fpCamera;
        private CinemachineImpulseSource _impulseSource;

        // Health constants
        private const float RegenDelay = 10f;
        private const float RegenRate = 10f;
        private const float MaxHealth = 100f;
        private const float AuthoritativeHealthShadowWindowSeconds = 0.25f;
        private const float OutOfBoundsKillYDefault = 600f;
        private const float OutOfBoundsRespawnYBuffer = 20f;
        private const int GunTagOobNonTaggedPenaltySeconds = 25;

        // Health state
        private Vector3? _lastHitPoint;
        private Vector3? _lastHitDirection;
        private float _lastDamageTime;
        private string _lastBodyPartTag;
        private bool _isRegenerating;
        private bool _deathStatePending;
        private bool _hasAuthoritativeHealthShadow;
        private float _authoritativeHealthShadow;
        private bool _authoritativeDeadShadow;
        private float _authoritativeHealthShadowValidUntil;
        private Coroutine _respawnTimeoutProbeCoroutine;
        private readonly RespawnClock _respawn = new();
        private readonly LifeAssists _assists = new();
        private Vector3 _respawnPosition;
        private Quaternion _respawnRotation;
        private bool PostMatch => _playerContext is { IsPostMatchFlowStarted: true };

        private struct HealthStateAuthorityRequest {
            public float HealthValue { get; set; }
            public bool IsDead { get; set; }
            public bool IncrementDeaths { get; set; }
            public Vector3 HitPoint { get; set; }
            public Vector3 HitDirection { get; set; }
            public string BodyPartTag { get; set; }
        }

        // Network variables (from PlayerController)
        public NetworkVariable<float> netHealth;
        public NetworkVariable<bool> netIsDead;
        public NetworkVariable<int> deaths;
        
        // Progression
        private readonly KillProgression _progression = new();

        private void Awake() {
            ValidateComponents();
        }

        private void ValidateComponents() {
            if(!PlayerContractResolver.TryResolve(this, ref playerContextSource, out _playerContext)) {
                DevLog.LogError("[PlayerHealthController] IPlayerCombatContext not found!");
                enabled = false;
                return;
            }

            if(_playerTransform == null) _playerTransform = _playerContext.PlayerTransform;
            if(_tagController == null) _tagController = GetComponent<PlayerTagController>();
            if(_playerRagdoll == null) _playerRagdoll = GetComponent<PlayerRagdoll>();
            if(_deathCameraController == null) _deathCameraController = GetComponent<DeathCameraController>();
            if(_weaponManager == null) _weaponManager = _playerContext.WeaponManager;
            if(_characterController == null) _characterController = _playerContext.CharacterController;
            if(_clientNetworkTransform == null) _clientNetworkTransform = _playerContext.ClientNetworkTransform;
            if(_playerModelRoot == null) _playerModelRoot = _playerContext.PlayerModelRoot;
            if(_worldWeaponSocket == null) _worldWeaponSocket = _playerContext.WorldWeaponSocket;
            if(_playerAnimator == null) _playerAnimator = _playerContext.PlayerAnimator;
            if(_fpCamera == null) _fpCamera = _playerContext.FpCamera;
            if(_impulseSource == null) _impulseSource = _playerContext.ImpulseSource;
        }

        public override void OnNetworkSpawn() {
            base.OnNetworkSpawn();
            NetworkManager.OnSessionOwnerPromoted += OnSessionOwnerPromoted;
            EventBus.Subscribe<PostMatchStartedEvent>(OnPostMatchStarted);
            _respawn.Reset();
            _assists.Clear();
            _progression.Reset();
            _deathStatePending = false;
            RefreshStateBindings();
            SyncHealthShadowFromReplicated();
        }

        public override void OnNetworkDespawn() {
            EventBus.Unsubscribe<PostMatchStartedEvent>(OnPostMatchStarted);
            if(NetworkManager != null) NetworkManager.OnSessionOwnerPromoted -= OnSessionOwnerPromoted;
            StopRespawnTimeoutProbe();
            base.OnNetworkDespawn();
        }

        private void OnSessionOwnerPromoted(ulong _) {
            _respawn.Reset();
            _deathStatePending = false;
            _assists.Clear();
            StopRespawnTimeoutProbe();
            RefreshStateBindings();
            SyncHealthShadowFromReplicated();
        }

        private void OnPostMatchStarted(PostMatchStartedEvent _) {
            _respawn.Reset();
            StopRespawnTimeoutProbe();
            if(HasCombatAuthority) _playerContext?.ReleaseRespawnReservation();
            if(IsOwner) EventBus.Publish(new RequestRespawnFadeInSignalEvent());
        }

        private void RefreshStateBindings() {
            if(_playerContext == null) {
                return;
            }

            netHealth = _playerContext.NetHealth;
            netIsDead = _playerContext.NetIsDead;
            deaths = _playerContext.Deaths;
        }

        /// <summary>Syncs authoritative health shadow from replicated network state.</summary>
        private void SyncHealthShadowFromReplicated() {
            if(netHealth == null || netIsDead == null) {
                return;
            }

            _authoritativeHealthShadow = Mathf.Clamp(netHealth.Value, 0f, MaxHealth);
            _authoritativeDeadShadow = netIsDead.Value;
            _hasAuthoritativeHealthShadow = true;
            _authoritativeHealthShadowValidUntil = Time.time;
        }

        private void CommitHealthShadow(float healthValue, bool isDead) {
            _authoritativeHealthShadow = Mathf.Clamp(healthValue, 0f, MaxHealth);
            _authoritativeDeadShadow = isDead;
            _hasAuthoritativeHealthShadow = true;
            _authoritativeHealthShadowValidUntil = Time.time + AuthoritativeHealthShadowWindowSeconds;
        }

        /// <summary>Resolves current authoritative health (from shadow or replicated).</summary>
        private float ResolveAuthoritativeHealth() {
            if(!_hasAuthoritativeHealthShadow || Time.time > _authoritativeHealthShadowValidUntil) {
                SyncHealthShadowFromReplicated();
            }

            return _hasAuthoritativeHealthShadow
                ? _authoritativeHealthShadow
                : Mathf.Clamp(netHealth != null ? netHealth.Value : MaxHealth, 0f, MaxHealth);
        }

        private bool ResolveAuthoritativeIsDead() {
            if(_hasAuthoritativeHealthShadow && _authoritativeDeadShadow) {
                return true;
            }

            return netIsDead is { Value: true };
        }

        /// <summary>
        /// Updates the player's health regeneration state based on time since last damage.
        /// </summary>
        public void UpdateAuthorityHealth() {
            RefreshStateBindings();
            if(!HasCombatAuthority) return;
            if(netIsDead == null || netHealth == null) return;

            switch(_respawn.Tick(Time.time, netIsDead.Value, PostMatch)) {
                case RespawnStep.Prepare:
                    PrepareRespawn();
                    break;
                case RespawnStep.Teleport:
                    _playerContext.ReleaseRespawnReservation();
                    ResetRagdollClientRpc(_respawnPosition, _respawnRotation);
                    break;
                case RespawnStep.Complete:
                    CompleteRespawn(_respawnPosition);
                    break;
            }

            if(netIsDead.Value || netHealth.Value >= MaxHealth) {
                _isRegenerating = false;
                return;
            }

            var timeSinceDamage = Time.time - _lastDamageTime;

            if(timeSinceDamage >= RegenDelay) {
                if(!_isRegenerating) {
                    _isRegenerating = true;
                }

                netHealth.Value = Mathf.Min(MaxHealth, netHealth.Value + RegenRate * Time.deltaTime);
            } else {
                _isRegenerating = false;
            }
        }

        /// <summary>
        /// Applies damage to the player on the server (authoritative).
        /// </summary>
        public bool ApplyDamageServer_Auth(in DamageApplicationRequest request) {
            RefreshStateBindings();
            if(!HasCombatAuthority || netIsDead == null || _deathStatePending) return false;
            if(PostMatch || ResolveAuthoritativeIsDead()) return false;

            var amount = request.Damage;
            var hitPoint = request.HitPoint;
            var hitDirection = request.HitDirection;
            var attackerId = request.AttackerClientId;
            var bodyPartTag = request.BodyPartTag;
            var isHeadshot = request.IsHeadshot;
            var weaponId = request.WeaponId;

            var activeMode = _playerContext != null && !string.IsNullOrEmpty(_playerContext.CurrentGameModeId)
                ? _playerContext.CurrentGameModeId
                : "Unknown";
            _ = isHeadshot;

            if(attackerId == ulong.MaxValue) {
                return HandleEnvironmentDamageAuthority(attackerId, hitPoint, hitDirection, bodyPartTag, activeMode);
            }

            UpdateDamageContactState(hitPoint, hitDirection, bodyPartTag);

            if(_playerContext is { IsGunTagMode: true }) {
                return HandleTagModeDamageAuthority(attackerId, hitPoint, amount);
            }

            return HandleStandardDamageAuthority(
                amount,
                attackerId,
                hitPoint,
                hitDirection,
                bodyPartTag,
                weaponId,
                activeMode);
        }

        private bool HandleEnvironmentDamageAuthority(ulong attackerId, Vector3 hitPoint, Vector3 hitDirection,
            string bodyPartTag, string activeMode) {
            var isOobTagMode = _playerContext is { IsGunTagMode: true };
            if(isOobTagMode && _tagController != null && !_tagController.IsTagged.Value) {
                _tagController.ApplyTimeTaggedDeltaAuthority(GunTagOobNonTaggedPenaltySeconds);
            }

            var healthBefore = ResolveAuthoritativeHealth();
            ApplyHealthStateAuthority(new HealthStateAuthorityRequest {
                HealthValue = 0f,
                IsDead = true,
                IncrementDeaths = true,
                HitPoint = hitPoint,
                HitDirection = hitDirection,
                BodyPartTag = bodyPartTag
            });
            CommitHealthShadow(0f, true);
            MarkDeathStateEntered("Environment", healthBefore, 0f, bodyPartTag, activeMode);

            TryForceHopballDrop("OutOfBoundsDeath");

            _assists.Clear();
            RecordDeathClientRpc(true);

            ReserveSpawnPointForDeath();
            DieClientRpc(_lastBodyPartTag);

            EventBus.Publish(new PlayerDiedEvent(OwnerClientId, attackerId, bodyPartTag));
            return true;
        }

        private void UpdateDamageContactState(Vector3 hitPoint, Vector3 hitDirection, string bodyPartTag) {
            _lastHitPoint = hitPoint;
            _lastHitDirection = hitDirection;
            _lastDamageTime = Time.time;
            _isRegenerating = false;
            _lastBodyPartTag = bodyPartTag;
        }

        private bool HandleTagModeDamageAuthority(ulong attackerId, Vector3 hitPoint, float amount) {
            var nonTaggedShootingTagged = false;
            if(NetworkManager.Singleton.ConnectedClients.TryGetValue(attackerId, out var attackerClient)) {
                if(attackerClient.PlayerObject == null) return false;
                var attackerTagController = attackerClient.PlayerObject.GetComponent<PlayerTagController>();

                if(attackerTagController != null && !attackerTagController.IsTagged.Value &&
                   _tagController != null && _tagController.IsTagged.Value) {
                    nonTaggedShootingTagged = true;
                    if(attackerTagController.TimeTagged > 0) {
                        attackerTagController.ApplyTimeTaggedDeltaAuthority(-1);
                    }

                    if(_playerContext != null) {
                        _playerContext.PlayHitEffects(hitPoint, amount);
                    }
                }
            }

            if(_tagController != null && !nonTaggedShootingTagged) {
                _tagController.HandleTagTransfer(attackerId, hitPoint, amount);
            }

            return false;
        }

        private bool HandleStandardDamageAuthority(float amount, ulong attackerId, Vector3 hitPoint, Vector3 hitDirection,
            string bodyPartTag, string weaponId, string activeMode) {
            var healthBefore = ResolveAuthoritativeHealth();
            var newHp = Mathf.Max(0f, healthBefore - amount);
            var actualDealt = healthBefore - newHp;
            var isLethalHit = newHp <= 0f;

            ApplyHealthStateAuthority(new HealthStateAuthorityRequest {
                HealthValue = newHp,
                IsDead = isLethalHit,
                IncrementDeaths = isLethalHit,
                HitPoint = hitPoint,
                HitDirection = hitDirection,
                BodyPartTag = bodyPartTag
            });
            CommitHealthShadow(newHp, isLethalHit);

            if(_playerContext != null) {
                _playerContext.PlayHitEffects(hitPoint, amount);
            }

            PlayerCombatController killer = null;
            if(NetworkManager.Singleton.ConnectedClients.TryGetValue(attackerId, out var attackerClient) &&
               attackerClient.PlayerObject != null && attackerClient.PlayerObject.TryGetComponent(out killer)) {
                killer.AddDamageDealtAuthority(actualDealt);
            }

            TrackAssistDamage(attackerId, actualDealt);

            if(!isLethalHit) return false;

            MarkDeathStateEntered(attackerId, healthBefore, newHp, _lastBodyPartTag, activeMode);
            TryForceHopballDrop("PlayerDeath");

            if(killer != null) {
                killer.AddKillAuthority();
                if(attackerId != OwnerClientId) killer.RecordKillClientRpc(weaponId);
            }

            AwardAssists(attackerId);
            RecordDeathClientRpc(false);
            ReserveSpawnPointForDeath();
            DieClientRpc(_lastBodyPartTag);
            EventBus.Publish(new PlayerDiedEvent(OwnerClientId, attackerId, _lastBodyPartTag));
            return true;
        }

        private void MarkDeathStateEntered(object attacker, float healthBefore, float healthAfter, string bodyPartTag,
            string activeMode) {
            _deathStatePending = true;
            StartRespawnTimeoutProbe();
            FlowLog.Emit(FlowEventIds.PlayerLethal,
                ("victim", OwnerClientId),
                ("attacker", attacker),
                ("healthBefore", healthBefore),
                ("healthAfter", healthAfter),
                ("bodyPart", bodyPartTag ?? "None"));
            FlowLog.Emit(FlowEventIds.PlayerDeathEntered,
                ("player", OwnerClientId),
                ("hasAuthority", HasCombatAuthority),
                ("isOwner", IsOwner),
                ("mode", activeMode),
                ("position", _playerTransform != null ? _playerTransform.position : transform.position));
        }

        // Run on the shooter's own player object, where movement is simulated locally.
        [Rpc(SendTo.Owner)]
        private void RecordKillClientRpc(string weaponId) {
            var speed = _playerContext != null ? _playerContext.FullVelocity.magnitude :
                _characterController != null ? _characterController.velocity.magnitude : 0f;
            var grounded = _playerContext != null ? _playerContext.IsGrounded :
                _characterController == null || _characterController.isGrounded;
            EventBus.Publish(_progression.Kill(OwnerClientId, speed, grounded, weaponId));
        }

        [Rpc(SendTo.Owner)]
        private void RecordDeathClientRpc(bool outOfBounds) {
            _progression.Reset();
            EventBus.Publish(new PlayerDeathProgressionEvent(OwnerClientId, outOfBounds));
        }

        [Rpc(SendTo.Everyone)]
        private void DieClientRpc(string bodyPartTag = null) {
            if(_playerRagdoll != null) {
                if(_lastHitPoint.HasValue && _lastHitDirection.HasValue)
                    _playerRagdoll.EnableRagdoll(_lastHitPoint, _lastHitDirection, bodyPartTag);
                else
                    _playerRagdoll.EnableRagdoll();
            }

            _playerContext?.SetRenderersEnabled(true);

            if(IsOwner) {
                FlowLog.Emit(FlowEventIds.PlayerControlState,
                    ("player", OwnerClientId),
                    ("enabled", false),
                    ("reason", "DeathEntered"));
                if(_weaponManager != null) {
                    _playerContext?.SetWeaponCameraEnabled(false);
                }

                EventBus.Publish(new HideHUDEvent());
                if(_deathCameraController != null) {
                    _deathCameraController.EnableDeathCamera();
                }

                var wasHoldingHopball = _playerContext is { IsHoldingHopball: true };
                _playerContext?.ApplyDeathShadowState(wasHoldingHopball);

                if(IsOwner && _fpCamera != null) {
                    _fpCamera.Lens.FieldOfView = _playerContext != null ? _playerContext.BaseFov : 80f;
                }
            }
        }

        /// <summary>
        /// Reserves a spawn point for the player when they die.
        /// Called on server side to prevent race conditions.
        /// </summary>
        private void ReserveSpawnPointForDeath() {
            if(!HasCombatAuthority) return;
            _playerContext?.ReserveRespawnPoint();
        }

        private void PrepareRespawn() {
            PrepareRespawnClientRpc();

            var isTeamBased = _playerContext is { IsTeamBasedMode: true };
            if(_playerContext == null || !_playerContext.TryGetReservedRespawnPose(out var position, out var rotation)) {
                if(_playerContext != null) {
                    _playerContext.GetFallbackRespawnPose(out position, out rotation);
                } else {
                    ResolveEmergencyRespawnPose(out position, out rotation);
                }
            }

            if(IsYLevelOutOfBoundsKillEnabled()) {
                var outOfBoundsKillY = GetOutOfBoundsKillY();
                if(position.y <= outOfBoundsKillY) {
                    _playerContext?.GetFallbackRespawnPose(out position, out rotation);

                    if(position.y <= outOfBoundsKillY) {
                        position.y = outOfBoundsKillY + OutOfBoundsRespawnYBuffer;
                    }
                }
            }
            FlowLog.Emit(FlowEventIds.PlayerRespawnStarted,
                ("player", OwnerClientId),
                ("spawnPoint", position),
                ("team", isTeamBased && _playerContext != null ? _playerContext.CurrentTeam.ToString() : "None"),
                ("wasRagdolled", _playerRagdoll != null && _playerRagdoll.IsRagdoll));

            _respawnPosition = position;
            _respawnRotation = rotation;
        }

        private void ResolveEmergencyRespawnPose(out Vector3 position, out Quaternion rotation) {
            position = _playerTransform != null ? _playerTransform.position : Vector3.zero;
            rotation = _playerTransform != null ? _playerTransform.rotation : Quaternion.identity;

            var spawnManager = SpawnManager.Instance;
            if(spawnManager == null) {
                return;
            }

            var fallbackSpawn = spawnManager.GetNextSpawnForRespawn();
            if(fallbackSpawn == null) {
                return;
            }

            var spawnTransform = fallbackSpawn.transform;
            position = spawnTransform.position;
            rotation = spawnTransform.rotation;
        }

        [Rpc(SendTo.Everyone)]
        private void PrepareRespawnClientRpc() {
            if(!IsOwner) return;
            if(PostMatch) return;
            EventBus.Publish(new RequestRespawnFadeTransitionEvent());
        }

        private void CompleteRespawn(Vector3 position) {
            _playerContext?.SetOutOfBoundsGraceWindow(2f);
            ResetHealthAndRegenerationState();
            var isDeadNow = netIsDead is { Value: true };
            var isRagdolledNow = _playerRagdoll != null && _playerRagdoll.IsRagdoll;
            FlowLog.Emit(FlowEventIds.PlayerRespawnCompleted,
                ("player", OwnerClientId),
                ("position", position),
                ("controlEnabled", true),
                ("isDead", isDeadNow),
                ("isRagdolled", isRagdolledNow));
            var outOfBoundsKillY = GetOutOfBoundsKillY();
            var isInBoundsForYLevel = !IsYLevelOutOfBoundsKillEnabled() || position.y > outOfBoundsKillY;
            if(isDeadNow || isRagdolledNow || !isInBoundsForYLevel) {
                FlowLog.Emit(FlowEventIds.AnomalyRespawnInvariant,
                    ("player", OwnerClientId),
                    ("isRagdoll", isRagdolledNow),
                    ("isInBounds", isInBoundsForYLevel),
                    ("position", position));
            }

            SignalFadeInStartClientRpc();
            RestoreControlClientRpc();
        }

        [Rpc(SendTo.Owner)]
        // ReSharper disable once MemberCanBeMadeStatic.Local
        private void SignalFadeInStartClientRpc() {
            EventBus.Publish(new RequestRespawnFadeInSignalEvent());
        }

        [Rpc(SendTo.Owner)]
        private void RestoreControlClientRpc() {
            if(PostMatch) return;
            if(_characterController != null) _characterController.enabled = true;
            FlowLog.Emit(FlowEventIds.PlayerControlState,
                ("player", OwnerClientId),
                ("enabled", true),
                ("reason", "RespawnComplete"));

            _playerContext?.ResetLookPitchFromRespawn();
            _playerContext?.ClearLookInput();

            _playerContext?.ResetVelocity();

            if(_fpCamera != null) {
                _fpCamera.transform.localRotation = Quaternion.identity;
            }

            EventBus.Publish(new ShowHUDEvent());

            ShowRespawnVisualsClientRpc(_playerTransform.position);

            var animator = _playerAnimator;
            if(animator != null) {
                animator.Rebind();
                animator.Update(0f);
            }

            if(_weaponManager != null) {
                _weaponManager.ApplyTpWeaponStateOnRespawn();
            }

            if(_playerContext == null) return;
            var sampledMove = _playerContext.ResampleHeldMovementInputFromRespawn("RespawnControlRestore");
            FlowLog.Emit(FlowEventIds.PlayerControlState,
                ("player", OwnerClientId),
                ("enabled", true),
                ("reason", "RespawnControlRestoreSampled"),
                ("sampledMove", sampledMove));
        }

        [Rpc(SendTo.Everyone)]
        private void ShowRespawnVisualsClientRpc(Vector3 expectedSpawnPosition) {
            if(PostMatch) return;
            if(IsOwner) {
                if(_weaponManager != null) {
                    _playerContext?.SetWeaponCameraEnabled(true);
                }

                if(_playerModelRoot != null && !_playerModelRoot.activeSelf) {
                    _playerModelRoot.SetActive(true);
                }

                var currentWorldWeapon = GetCurrentWorldWeapon();
                if(currentWorldWeapon != null && !currentWorldWeapon.activeSelf) {
                    currentWorldWeapon.SetActive(true);
                }

                _playerContext?.InvalidateRendererCache();
                _playerContext?.ApplyOwnerDefaultShadowState();

                _playerContext?.ResetWeaponState(resetAllAmmo: true, switchToWeapon0: true, updateHUD: true);
            } else {
                StartCoroutine(ShowVisualsAfterPositionSync(expectedSpawnPosition));
            }

            if(_weaponManager != null) {
                _weaponManager.ApplyTpWeaponStateOnRespawn();
            }
        }

        [Rpc(SendTo.Everyone)]
        private void ResetRagdollClientRpc(Vector3 position, Quaternion rotation) {
            if(PostMatch) return;
            if(_playerRagdoll != null) {
                _playerRagdoll.DisableRagdoll();
            }

            _playerContext?.InvalidateRendererCache();

            HideVisuals();

            ResetAnimatorState(_playerAnimator);

            if(!IsOwner) return;
            if(_deathCameraController != null) {
                _deathCameraController.DisableDeathCamera();
            }

            TeleportOwnerClientRpc(position, rotation);
        }

        [Rpc(SendTo.Owner)]
        private void TeleportOwnerClientRpc(Vector3 spawn, Quaternion rotation) {
            if(PostMatch) return;
            _ = TeleportAndNotifyAsync(spawn, rotation);
        }

        private async UniTaskVoid TeleportAndNotifyAsync(Vector3 spawn, Quaternion rotation) {
            if(_characterController != null) _characterController.enabled = false;

            if(_clientNetworkTransform != null) {
                _clientNetworkTransform.Teleport(spawn, rotation, Vector3.one);
            } else {
                _playerTransform.SetPositionAndRotation(spawn, rotation);
            }

            // Track respawn time to prevent landing sounds on respawn
            _playerContext?.ResetSpawnAnimationTime();

            await UniTask.WaitForFixedUpdate();
            await UniTask.WaitForFixedUpdate();

            var currentPos = _playerTransform.position;
            var distanceMoved = Vector3.Distance(currentPos, spawn);
            if(distanceMoved > 0.1f) {
                await UniTask.Delay(50);
            }
        }

        private void HideVisuals() {
            _playerContext?.SetRenderersEnabled(false);
        }

        private IEnumerator ShowVisualsAfterPositionSync(Vector3 expectedPosition) {
            const int maxWaitFrames = 10;
            var framesWaited = 0;

            while(framesWaited < maxWaitFrames) {
                var distance = Vector3.Distance(_playerTransform.position, expectedPosition);
                if(distance < 5f) {
                    break;
                }

                framesWaited++;
                yield return null;
            }

            if(!PostMatch) ShowVisuals();
        }

        /// <summary>
        /// Shows the player's visuals and shadow.
        /// </summary>
        private void ShowVisuals() {
            _playerContext?.InvalidateRendererCache();

            if(_playerModelRoot != null && !_playerModelRoot.activeSelf) {
                _playerModelRoot.SetActive(true);
            }

            _playerContext?.SetRenderersEnabled(true);
            _playerContext?.ApplyVisibleShadowState();
            _playerContext?.ForceRendererBoundsUpdate();
        }

        /// <summary>
        /// Resets the player's health and regeneration state.
        /// </summary>
        public void ResetHealthAndRegenerationState() {
            RefreshStateBindings();
            if(!HasCombatAuthority) return;

            _respawn.Reset();
            _assists.Clear();
            CommitHealthShadow(MaxHealth, false);
            StopRespawnTimeoutProbe();
            if(netIsDead != null) {
                netIsDead.Value = false;
            }

            if(netHealth != null) {
                netHealth.Value = 100f;
            }

            _lastDamageTime = Time.time - RegenDelay;
            _isRegenerating = false;
            _deathStatePending = false;

            // Tag mode: reset tagged state on respawn
            if(_tagController != null) {
                _tagController.ResetTagState();
            }
        }

        private void ApplyHealthStateAuthority(in HealthStateAuthorityRequest request) {
            if(netHealth != null) {
                netHealth.Value = Mathf.Clamp(request.HealthValue, 0f, MaxHealth);
            }

            if(netIsDead != null) {
                netIsDead.Value = request.IsDead;
            }

            if(request.IncrementDeaths && deaths != null) {
                deaths.Value++;
            }

            _lastHitPoint = request.HitPoint;
            _lastHitDirection = request.HitDirection;
            _lastDamageTime = Time.time;
            _isRegenerating = false;
            _lastBodyPartTag = string.IsNullOrEmpty(request.BodyPartTag) ? null : request.BodyPartTag;
            _deathStatePending = request.IsDead;
        }

        private void AddDamageDealtAuthority(float delta) {
            if(delta <= 0f || _playerContext?.DamageDealt == null) return;
            _playerContext.DamageDealt.Value += delta;
        }

        private void AddKillAuthority() {
            if(_playerContext?.Kills == null) return;
            _playerContext.Kills.Value++;
            var timer = MatchTimerManager.Instance;
            if(timer != null) timer.RecordTeamKill(_playerContext.CurrentTeam);
        }

        private void AddAssistAuthority() {
            if(_playerContext?.Assists == null) return;
            _playerContext.Assists.Value++;
        }

        private static void ResetAnimatorState(Animator animator) {
            if(animator == null) return;
            animator.Rebind();
            animator.Update(0f);
        }

        /// <summary>
        /// Gets the currently equipped world weapon GameObject from the weapon socket.
        /// </summary>
        private GameObject GetCurrentWorldWeapon() {
            if(_weaponManager == null) return null;
            var worldWeapon = _weaponManager.CurrentWorldWeaponInstance;
            if(worldWeapon != null && worldWeapon.activeSelf) {
                return worldWeapon;
            }

            if(_worldWeaponSocket == null) return null;
            foreach(Transform child in _worldWeaponSocket) {
                if(child.gameObject.activeSelf) {
                    return child.gameObject;
                }
            }

            return null;
        }

        private void TrackAssistDamage(ulong attackerId, float damage) {
            if(attackerId == ulong.MaxValue || damage <= 0f || attackerId == OwnerClientId) return;

            _assists.Record(attackerId, damage, Time.time);
        }

        private void AwardAssists(ulong killerId) {
            foreach(var attacker in _assists.Eligible(killerId, Time.time)) {
                if(!NetworkManager.Singleton.ConnectedClients.TryGetValue(attacker, out var client)) continue;
                if(client.PlayerObject == null) continue;
                if(client.PlayerObject.TryGetComponent<PlayerCombatController>(out var assistHealthController)) {
                    assistHealthController.AddAssistAuthority();
                }
            }

            _assists.Clear();
        }

        private void TryForceHopballDrop(string reason) {
            FlowLog.Emit(FlowEventIds.HopballForcedDrop,
                ("player", OwnerClientId),
                ("reason", reason));
            EventBus.Publish(new PlayerHopballDeathDropRequestedEvent(OwnerClientId, reason));
        }

        private void StartRespawnTimeoutProbe() {
            if(!HasCombatAuthority) return;
            if(_respawnTimeoutProbeCoroutine != null) {
                StopCoroutine(_respawnTimeoutProbeCoroutine);
            }
            _respawnTimeoutProbeCoroutine = StartCoroutine(RespawnTimeoutProbeCoroutine());
        }

        private void StopRespawnTimeoutProbe() {
            if(_respawnTimeoutProbeCoroutine == null) return;
            StopCoroutine(_respawnTimeoutProbeCoroutine);
            _respawnTimeoutProbeCoroutine = null;
        }

        private IEnumerator RespawnTimeoutProbeCoroutine() {
            const float timeoutSeconds = 10f;
            yield return new WaitForSeconds(timeoutSeconds);
            _respawnTimeoutProbeCoroutine = null;
            if(!HasCombatAuthority || netIsDead == null || netIsDead.Value == false) yield break;
            FlowLog.Emit(FlowEventIds.AnomalyDeathRespawnTimeout,
                ("player", OwnerClientId),
                ("elapsed", timeoutSeconds),
                ("phase", "DeadAwaitingRespawn"));
        }

        private float GetOutOfBoundsKillY() {
            return _playerContext != null ? _playerContext.GetOutOfBoundsKillY() : OutOfBoundsKillYDefault;
        }

        private bool IsYLevelOutOfBoundsKillEnabled() {
            return _playerContext == null || _playerContext.IsYLevelOutOfBoundsKillEnabled();
        }
    }
}

