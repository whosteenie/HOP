using System;
using System.Collections.Generic;
using Diagnostics;
using Events;
using Game.Player.Core;
using Network.Core;
using OSI;
using Network.AntiCheat;
using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.Hopball {
    public class HopballController : NetworkBehaviour {
    private bool EnsureServerAuthority(string action) {
        if(HasHopballAuthority) return true;
        AntiCheatLogger.LogAuthorityViolate($"Hopball.{action}", OwnerClientId);
        return false;
    }

    public readonly int IntensityID = Shader.PropertyToID("_EmissionIntensity");
    public readonly int DissolveAmountID = Shader.PropertyToID("_DissolveAmount");

    private const float EnergySmoothing = 3.5f;
    private const float DissolveSmoothing = 2f;
    private const float MaxEnergy = 20;
    private const float VisualWriteEpsilon = 0.0001f;
    private readonly Vector3 _maxEffectScale = new(0.45f, 0.45f, 0.45f);
    private readonly Vector3 _minEffectScale = new(0.23f, 0.23f, 0.23f);

    // Network-synced energy (server-authoritative)
    private readonly NetworkVariable<float> _networkEnergy = new(value: MaxEnergy);

    // The next point is due on the same server timeline after a promotion.
    private readonly NetworkVariable<double> _nextDrainAt = new(-1d);
    private const double DrainInterval = 2d;

    public static int DueEnergyTicks(double deadline, double now, int remaining) {
        if(deadline < 0d || now < deadline || remaining <= 0) return 0;
        return (int)Math.Min(remaining, 1d + Math.Floor((now - deadline) / DrainInterval));
    }

    [Header("World Model Components (on this prefab)")]
    [SerializeField] private MeshRenderer meshRenderer;

    [SerializeField] private Transform effects;
    [SerializeField] private Light effectLight;
    [SerializeField] private Target target;
    [SerializeField] private Collider hopballCollider; // Collider to disable when equipped
    [SerializeField] private Rigidbody hopballRigidbody;
    [SerializeField] private GameObject godrayEffect;

    private NetworkTransform _networkTransform;
    private readonly HashSet<Collider> _ignoredPlayerColliders = new();
    private bool _isIgnoringPlayerCollisions;

    public float VisualEnergyRatio => Mathf.Clamp01(_displayEnergy / MaxEnergy);
    public bool IsEquipped => _state.Value.Phase == BallPhase.Held;
    public bool IsDropped => _state.Value.Phase == BallPhase.Dropped;
    public bool IsAwaitingRespawn => _state.Value.Phase is BallPhase.Waiting or BallPhase.Dissolved;
    public ulong? HolderId => IsEquipped ? _state.Value.Holder : (ulong?)null;
    public PlayerController HolderController {
        get {
            if(!IsEquipped || NetworkManager == null ||
               !NetworkManager.ConnectedClients.TryGetValue(_state.Value.Holder, out var client) ||
               client.PlayerObject == null) return null;
            return client.PlayerObject.GetComponent<PlayerController>();
        }
    }

    public Rigidbody Rigidbody => hopballRigidbody;

    private float DissolveAmount { get; set; }
    private float _displayEnergy = MaxEnergy;
    private Vector3 _lastAppliedEffectScale = new(float.NaN, float.NaN, float.NaN);
    private float _lastAppliedLightIntensity = float.NaN;
    private float _lastAppliedEmissionIntensity = float.NaN;
    private float _lastAppliedDissolveAmount = float.NaN;
    public HopballVisualState CurrentVisualState { get; private set; }

    public bool IsDissolving { get; private set; }


    private bool HasHopballAuthority => NetworkAuthority.HasGlobalAuthority(this);
    private bool _sessionOwnerCallbacksRegistered;

    /// <summary>
    /// Gets the current emission intensity from the world hopball material.
    /// Returns 0 if material is not available or renderer is disabled.
    /// </summary>
    private float CurrentEmissionIntensity => meshRenderer.material.GetFloat(IntensityID);

    /// <summary>
    /// Gets the current effect scale from the world hopball effects transform.
    /// Returns zero vector if effects are not available or if dissolving.
    /// During dissolve, returns zero to ensure FP visuals don't show effects.
    /// </summary>
    private Vector3 CurrentEffectScale => IsDissolving ? Vector3.zero : effects.localScale;

    /// <summary>
    /// Gets the current light intensity from the world hopball light.
    /// Returns 0 if light is not available, disabled, or if dissolving.
    /// During dissolve, returns zero to ensure FP visuals don't show effects.
    /// </summary>
    private float CurrentLightIntensity => IsDissolving ? 0f : effectLight.intensity;

    // A single snapshot prevents a new session owner observing "held" without a carrier.
    internal enum BallPhase : byte { Fresh, Held, Dropped, Waiting, Dissolved }

    internal struct BallState : INetworkSerializable, IEquatable<BallState> {
        public BallPhase Phase;
        public ulong Holder;

        public void NetworkSerialize<T>(BufferSerializer<T> serializer) where T : IReaderWriter {
            serializer.SerializeValue(ref Phase);
            serializer.SerializeValue(ref Holder);
        }

        public bool Equals(BallState other) => Phase == other.Phase && Holder == other.Holder;
    }

    private readonly NetworkVariable<BallState> _state = new();

    public static event Action<HopballVisualState> VisualStateChanged;

    public readonly struct HopballVisualState {
        public readonly Vector3 EffectScale;
        public readonly float LightIntensity;
        public readonly float EmissionIntensity;
        public readonly float DissolveAmount;
        public readonly bool TargetEnabled;

        public HopballVisualState(Vector3 effectScale, float lightIntensity, float emissionIntensity,
            float dissolveAmount, bool targetEnabled) {
            EffectScale = effectScale;
            LightIntensity = lightIntensity;
            EmissionIntensity = emissionIntensity;
            DissolveAmount = dissolveAmount;
            TargetEnabled = targetEnabled;
        }
    }

    public override void OnNetworkSpawn() {
        base.OnNetworkSpawn();
        NetworkAuthority.TryConfigureSessionOwnerObject(this);
        RegisterSessionOwnerCallbacks();
        EventBus.Subscribe<PostMatchBlackoutReadyEvent>(OnPostMatchBlackoutReady);
        
        // Cache NetworkTransform reference
        if(_networkTransform == null) {
            _networkTransform = GetComponent<NetworkTransform>();
        }

        _networkEnergy.OnValueChanged += OnEnergyChanged;

        if(HopballSpawnManager.Instance != null) HopballSpawnManager.Instance.RegisterBall(this);
        _state.OnValueChanged += OnStateChanged;
        ResetToInitialState();
        ApplyPresentation(_state.Value);
    }

    public override void OnNetworkDespawn() {
        base.OnNetworkDespawn();
        EventBus.Unsubscribe<PostMatchBlackoutReadyEvent>(OnPostMatchBlackoutReady);

        _networkEnergy.OnValueChanged -= OnEnergyChanged;
        _state.OnValueChanged -= OnStateChanged;
        UnregisterSessionOwnerCallbacks();
    }

    private void RegisterSessionOwnerCallbacks() {
        if(_sessionOwnerCallbacksRegistered || NetworkManager == null) return;
        NetworkManager.OnSessionOwnerPromoted += OnSessionOwnerPromoted;
        _sessionOwnerCallbacksRegistered = true;
    }

    private void UnregisterSessionOwnerCallbacks() {
        if(!_sessionOwnerCallbacksRegistered || NetworkManager == null) return;
        NetworkManager.OnSessionOwnerPromoted -= OnSessionOwnerPromoted;
        _sessionOwnerCallbacksRegistered = false;
    }

    private void OnSessionOwnerPromoted(ulong _) {
        if(!HasHopballAuthority) {
            return;
        }

        NetworkAuthority.TryConfigureSessionOwnerObject(this);
        // Only a loose ball should resume simulation on the new authority.
        hopballRigidbody.isKinematic = !IsDropped;
    }

    private void OnPostMatchBlackoutReady(PostMatchBlackoutReadyEvent _) {
        var targets = GetComponentsInChildren<Target>(true);
        foreach(var t in targets) {
            if(t != null) {
                t.enabled = false;
            }
        }
    }

    private void OnEnergyChanged(float previous, float current) {
        // Award scoring points as energy depletes (server only, while equipped)
        if(!HasHopballAuthority || !IsEquipped || !(previous > current)) return;
        var energyDepleted = previous - current;
        if(HolderId is ulong holder) EventBus.Publish(new HopballEnergyDepletedEvent(holder, energyDepleted));
    }

    private void Update() {
        if(!IsSpawned) return;

        if(HasHopballAuthority && HasAuthority && IsEquipped) {
            var due = DueEnergyTicks(_nextDrainAt.Value, NetworkManager.ServerTime.Time,
                Mathf.CeilToInt(_networkEnergy.Value));
            if(due > 0) {
                _nextDrainAt.Value += due * DrainInterval;
                _networkEnergy.Value = Mathf.Max(0f, _networkEnergy.Value - due);
            }
        }

        // Update effects on all clients every frame (for visual syncing)
        // Effects now only update when state actually changes; no per-frame visual polling required

        // Handle dissolve effect when energy is 0
        if(_networkEnergy.Value <= 0 && !IsDissolving && !IsAwaitingRespawn) {
            IsDissolving = true;
            FlowLog.Emit(FlowEventIds.HopballDissolveStarted,
                ("hopballNetId", NetworkObjectId),
                ("energy", _networkEnergy.Value),
                ("holder", HolderController != null ? HolderController.OwnerClientId.ToString() : "None"));
            SetEffectsScaleToZero();
        }

        // Smoothly interpolate display energy every frame for visual effects
        SmoothDisplayEnergy(Time.deltaTime);

        if(IsAwaitingRespawn) {
            return;
        }

        if(IsDissolving) {
            HandleDissolve();
        } else if(DissolveAmount > 0f) {
            DissolveAmount = 0f;
            if(ApplyDissolveAmount(DissolveAmount)) {
                NotifyVisualStateChanged(false);
            }
        }
    }

    private void SmoothDisplayEnergy(float deltaTime) {
        if(Mathf.Approximately(_displayEnergy, _networkEnergy.Value)) return;
        _displayEnergy = Mathf.Lerp(_displayEnergy, _networkEnergy.Value,
            1f - Mathf.Exp(-EnergySmoothing * deltaTime));
        UpdateEffects(_displayEnergy);
    }

    private void UpdateEffects(float energy) {
        var energyRatio = energy > 0 ? energy / MaxEnergy : 0f;
        var targetScale = Vector3.Lerp(_minEffectScale, _maxEffectScale, energyRatio);
        var changed = false;

        if(effects != null && HasSignificantDelta(_lastAppliedEffectScale, targetScale)) {
            effects.localScale = targetScale;
            _lastAppliedEffectScale = targetScale;
            changed = true;
        }

        if(effectLight != null && HasSignificantDelta(_lastAppliedLightIntensity, energyRatio)) {
            effectLight.intensity = energyRatio;
            _lastAppliedLightIntensity = energyRatio;
            changed = true;
        }

        if(meshRenderer != null && HasSignificantDelta(_lastAppliedEmissionIntensity, energyRatio)) {
            meshRenderer.material.SetFloat(IntensityID, energyRatio);
            _lastAppliedEmissionIntensity = energyRatio;
            changed = true;
        }

        if(changed) {
            NotifyVisualStateChanged(false);
        }
    }

    public void Equip(PlayerController controller) {
        if(!EnsureServerAuthority(nameof(Equip)) || controller == null) return;
        _nextDrainAt.Value = NetworkManager.ServerTime.Time + DrainInterval;
        _state.Value = new BallState { Phase = BallPhase.Held, Holder = controller.OwnerClientId };
        EventBus.Publish(new HopballPickedUpEvent(controller.OwnerClientId));
        FlowLog.Emit(FlowEventIds.HopballHoldStateChanged,
            ("hopballNetId", NetworkObjectId), ("isEquipped", true), ("holder", controller.OwnerClientId));
    }

    public void RespawnAtLocation(Vector3 position, Quaternion rotation) {
        if(!EnsureServerAuthority(nameof(RespawnAtLocation))) return;
        _networkEnergy.Value = MaxEnergy;
        RepositionAtLocation(position, rotation);
    }

    public void RepositionAtLocation(Vector3 position, Quaternion rotation) {
        if(!EnsureServerAuthority(nameof(RepositionAtLocation))) return;
        transform.SetParent(null);
        transform.SetPositionAndRotation(position, rotation);
        if(_networkTransform != null && _networkTransform.CanCommitToTransform) {
            _networkTransform.Teleport(position, rotation, transform.localScale);
        }
        if(_state.Value.Phase == BallPhase.Fresh) {
            ResetToInitialState();
            ApplyPresentation(_state.Value);
        } else {
            _state.Value = default;
        }
    }

    public void SetDropped() {
        if(!EnsureServerAuthority(nameof(SetDropped))) return;
        var previousHolder = HolderId;
        if(!previousHolder.HasValue) return;
        _state.Value = new BallState { Phase = BallPhase.Dropped, Holder = previousHolder.Value };
        EventBus.Publish(new HopballDroppedEvent(previousHolder.Value));
        FlowLog.Emit(FlowEventIds.HopballHoldStateChanged,
            ("hopballNetId", NetworkObjectId), ("isEquipped", false), ("holder", "None"));
    }

    private void OnStateChanged(BallState previous, BallState current) {
        if(previous.Phase == BallPhase.Held) {
            if(current.Phase == BallPhase.Dissolved) {
                EventBus.Publish(new HopballHolderCleanupRequestedEvent(previous.Holder));
            }
            EventBus.Publish(new HopballDropPresentationEvent(previous.Holder));
            EventBus.Publish(new HopballVisualCleanupRequestedEvent());
        } else if(current.Phase == BallPhase.Dropped) {
            // Pickup and death may coalesce into a single snapshot on observers.
            EventBus.Publish(new HopballDropPresentationEvent(current.Holder));
        }
        if(current.Phase == BallPhase.Fresh) ResetToInitialState();
        ApplyPresentation(current);
    }

    private void ApplyPresentation(BallState state) {
        target.enabled = IsDropped && !IsDissolving;
        if(IsEquipped || IsAwaitingRespawn) {
            hopballRigidbody.isKinematic = true;
            HideRealHopball();
        } else {
            ShowRealHopball();
            SetPlayerCollisionIgnored(IsDropped);
        }
        NotifyVisualStateChanged(true);
        if(IsEquipped) {
            EventBus.Publish(new HopballEquippedPresentationEvent(NetworkObject, state.Holder));
        }
    }

    public void OnPlayerColliderRegistered(Collider col) {
        if(!_isIgnoringPlayerCollisions || hopballCollider == null) return;
        if(col == null) return;
        if(_ignoredPlayerColliders.Add(col)) {
            Physics.IgnoreCollision(hopballCollider, col, true);
        }
    }

    public void OnPlayerColliderUnregistered(Collider col) {
        if(col == null) return;
        if(_ignoredPlayerColliders.Remove(col) && hopballCollider != null) {
            Physics.IgnoreCollision(hopballCollider, col, false);
        }
    }

    private void SetPlayerCollisionIgnored(bool ignore) {
        if(hopballCollider == null) return;
        if(_isIgnoringPlayerCollisions == ignore) return;

        _isIgnoringPlayerCollisions = ignore;
        if(IsSpawned) {
            EventBus.Publish(new HopballCollisionIgnoreStateChangedEvent(NetworkObjectId, ignore));
        }

        if(ignore) {
            return;
        }

        foreach(var col in _ignoredPlayerColliders) {
            if(col != null) Physics.IgnoreCollision(hopballCollider, col, false);
        }

        _ignoredPlayerColliders.Clear();
    }

    private void NotifyVisualStateChanged(bool forceBroadcast) {
        // Always refresh CurrentVisualState, even if no listeners are registered yet.
        // Some visuals (e.g. HopballVisual.OnEnable) read CurrentVisualState immediately on enable.
        var state = new HopballVisualState(
            CurrentEffectScale,
            CurrentLightIntensity,
            CurrentEmissionIntensity,
            DissolveAmount,
            target != null && target.enabled
        );

        var changed = forceBroadcast || !ApproximatelyEquals(CurrentVisualState, state);
        CurrentVisualState = state;

        if(!changed) return;
        if(VisualStateChanged == null) return;
        VisualStateChanged.Invoke(state);
    }

    private static bool ApproximatelyEquals(HopballVisualState a, HopballVisualState b) {
        const float epsilon = 0.0001f;
        return (a.EffectScale - b.EffectScale).sqrMagnitude < epsilon &&
               Mathf.Abs(a.LightIntensity - b.LightIntensity) < epsilon &&
               Mathf.Abs(a.EmissionIntensity - b.EmissionIntensity) < epsilon &&
               Mathf.Abs(a.DissolveAmount - b.DissolveAmount) < epsilon &&
               a.TargetEnabled == b.TargetEnabled;
    }

    private void SetEffectsScaleToZero() {
        if(effects != null) {
            effects.localScale = Vector3.zero;
            _lastAppliedEffectScale = Vector3.zero;
        }

        if(effectLight != null) {
            effectLight.intensity = 0f;
            _lastAppliedLightIntensity = 0f;
        }

        NotifyVisualStateChanged(false);
    }

    /// <summary>
    /// Handles the dissolve effect when energy reaches zero.
    /// Lerps dissolveAmount from 0 to 1, then triggers respawn.
    /// </summary>
    private void HandleDissolve() {
        // Progress dissolve from current amount to 1
        DissolveAmount = Mathf.Lerp(DissolveAmount, 1f, DissolveSmoothing * Time.deltaTime);

        // Check if we've reached completion threshold (0.9f is visually complete)
        // Once threshold is reached, clamp to 1.0 to ensure immediate completion detection
        if(DissolveAmount >= 0.9f) {
            DissolveAmount = 1f;
            if(ApplyDissolveAmount(DissolveAmount)) {
                NotifyVisualStateChanged(false);
            }
            if(HasHopballAuthority) CompleteDissolve();
        } else {
            if(ApplyDissolveAmount(DissolveAmount)) {
                NotifyVisualStateChanged(false);
            }
        }
    }

    /// <summary>
    /// Handles the completion of the dissolve effect - removes from player and respawns.
    /// </summary>
    private void CompleteDissolve() {
        if(IsDissolving == false) return; // Prevent multiple calls
        FlowLog.Emit(FlowEventIds.HopballDissolveCompleted,
            ("hopballNetId", NetworkObjectId),
            ("respawnDelay", "ConfiguredBySpawnManager"));

        EventBus.Publish(new HopballRespawnRequestedEvent(NetworkObjectId, "DissolveComplete"));
    }

    public void PrepareForRespawnDelay() {
        if(!EnsureServerAuthority(nameof(PrepareForRespawnDelay))) return;
        if(IsAwaitingRespawn) return;
        _state.Value = new BallState { Phase = IsDissolving ? BallPhase.Dissolved : BallPhase.Waiting };
    }

    /// <summary>
    /// Hides the real hopball by disabling all visual components and collider.
    /// Used when equipped so only visuals are shown.
    /// </summary>
    private void HideRealHopball() {
        meshRenderer.enabled = false;
        effects.gameObject.SetActive(false);
        effectLight.enabled = false;
        hopballCollider.enabled = false;
        godrayEffect.SetActive(false);
    }

    private void ShowRealHopball() {
        meshRenderer.enabled = true;
        effects.gameObject.SetActive(true);
        effectLight.enabled = true;
        hopballCollider.enabled = true;
        meshRenderer.shadowCastingMode = ShadowCastingMode.On;
        godrayEffect.SetActive(!IsDropped);
    }

    /// <summary>
    /// Resets hopball to initial spawn state (full energy, no dissolve, enabled components).
    /// Called on spawn and when respawning.
    /// </summary>
    private void ResetToInitialState() {
        IsDissolving = false;
        InvalidateVisualCache();
        _displayEnergy = _networkEnergy.Value;
        UpdateEffects(_displayEnergy);

        DissolveAmount = 0f;
        ApplyDissolveAmount(DissolveAmount);

        if(!hopballRigidbody.isKinematic) {
            hopballRigidbody.linearVelocity = Vector3.zero;
            hopballRigidbody.angularVelocity = Vector3.zero;
        }
        hopballRigidbody.isKinematic = true;
        SetPlayerCollisionIgnored(false);
    }

    private static bool HasSignificantDelta(float lastValue, float nextValue) {
        return float.IsNaN(lastValue) || Mathf.Abs(lastValue - nextValue) > VisualWriteEpsilon;
    }

    private static bool HasSignificantDelta(Vector3 lastValue, Vector3 nextValue) {
        return float.IsNaN(lastValue.x) || (lastValue - nextValue).sqrMagnitude > VisualWriteEpsilon * VisualWriteEpsilon;
    }

    private bool ApplyDissolveAmount(float dissolveAmount) {
        if(meshRenderer == null || !HasSignificantDelta(_lastAppliedDissolveAmount, dissolveAmount)) {
            return false;
        }

        meshRenderer.material.SetFloat(DissolveAmountID, dissolveAmount);
        _lastAppliedDissolveAmount = dissolveAmount;
        return true;
    }

    /// <summary>Clears cached visual write values so the next update re-applies.</summary>
    private void InvalidateVisualCache() {
        _lastAppliedEffectScale = new Vector3(float.NaN, float.NaN, float.NaN);
        _lastAppliedLightIntensity = float.NaN;
        _lastAppliedEmissionIntensity = float.NaN;
        _lastAppliedDissolveAmount = float.NaN;
    }
    }
}
