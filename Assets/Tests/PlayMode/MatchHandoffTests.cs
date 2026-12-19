using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using Game.Match;
#if UNITY_EDITOR
using Game.Hopball;
using Game.Player.Core;
#endif
using Game.Weapon.Core;
using NUnit.Framework;
using Unity.Netcode;
using Unity.Netcode.Transports.UTP;
using UnityEngine;
using UnityEngine.TestTools;
using Object = UnityEngine.Object;

namespace Tests.PlayMode {
    // Local DAHost supplies NGO's state service. All peers share a process,
    // so resolve replicas through the peer's spawn table, never the singleton.
    public class MatchHandoffTests {
        private readonly List<NetworkManager> _peers = new();
        private GameObject _prefab;
        private WeaponData _weapon;
        private ulong _objectId;
#if UNITY_EDITOR
        private GameObject _ballPrefab;
        private ulong _ballId;

        private HopballController Ball(NetworkManager peer) =>
            peer.SpawnManager.SpawnedObjects.TryGetValue(_ballId, out var obj)
                ? obj.GetComponent<HopballController>() : null;

        private static NetworkVariable<T> BallField<T>(HopballController ball, string name) {
            var field = typeof(HopballController).GetField(name, BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(field, Is.Not.Null, name);
            return (NetworkVariable<T>)field.GetValue(ball);
        }

        private void EquipBall(NetworkManager peer) {
            // The service peer is also client zero. An inactive carrier supplies that
            // ID without starting input, Steam, movement or player presentation.
            var carrier = new GameObject("QA carrier");
            carrier.SetActive(false);
            try {
                var player = carrier.AddComponent<PlayerController>();
                Assert.That(player.OwnerClientId, Is.EqualTo(_peers[0].LocalClientId));
                Ball(peer).Equip(player);
            } finally {
                Object.DestroyImmediate(carrier);
            }
        }
#endif

        private static ushort FreePort() {
            using var socket = new UdpClient(new IPEndPoint(IPAddress.Loopback, 0));
            return (ushort)((IPEndPoint)socket.Client.LocalEndPoint).Port;
        }

        private NetworkManager Peer(string name, ushort port) {
            var go = new GameObject(name);
            var manager = go.AddComponent<NetworkManager>();
            _peers.Add(manager);
            var transport = go.AddComponent<UnityTransport>();
            transport.SetConnectionData("127.0.0.1", port, "127.0.0.1");
            var config = manager.NetworkConfig ??= new NetworkConfig();
            config.NetworkTransport = transport;
            config.NetworkTopology = NetworkTopologyTypes.DistributedAuthority;
            config.EnableSceneManagement = true;
            config.AutoSpawnPlayerPrefabClientSide = false;
            config.Prefabs.Add(new NetworkPrefab { Prefab = _prefab });
#if UNITY_EDITOR
            config.Prefabs.Add(new NetworkPrefab { Prefab = _ballPrefab });
#endif
            return manager;
        }

        private MatchPlayerStateProxy State(NetworkManager peer) =>
            peer.SpawnManager.SpawnedObjects.TryGetValue(_objectId, out var obj)
                ? obj.GetComponent<MatchPlayerStateProxy>() : null;

        private IEnumerator Until(string phase, Func<bool> check) {
            var deadline = Time.realtimeSinceStartup + 10f;
            while(!check()) {
                if(Time.realtimeSinceStartup >= deadline) {
                    var snapshot = string.Join("; ", _peers.Select(p => {
                        if(!p.IsListening) return p.name + " offline";
                        var state = State(p);
                        return $"peer={p.LocalClientId} session={p.CurrentSessionOwner} localOwner={p.LocalClient.IsSessionOwner} " +
                               $"objectOwner={state?.OwnerClientId} authority={state?.HasAuthority} sessionObject={state?.NetworkObject.IsOwnershipSessionOwner} " +
                               $"roster={string.Join(",",p.ConnectedClientsIds)} visible={string.Join(",",p.ConnectedClientsIds.Where(id => state != null && state.NetworkObject.IsNetworkVisibleTo(id)))}";
                    }));
                    Assert.Fail($"Timed out during {phase}. {snapshot}");
                }
                yield return null;
            }
            Debug.Log("[HOP QA] Passed " + phase);
        }

        private IEnumerator Promote(NetworkManager next, NetworkManager departed = null) {
            // Same internal entry point used by NGO's DAHost tests. Fail loudly on API changes.
            var promote = typeof(NetworkManager).GetMethod("PromoteSessionOwner",
                BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
            Assert.That(promote, Is.Not.Null);
            var id = next.LocalClientId;
            promote.Invoke(_peers[0], new object[] { id });
            yield return Until("promotion to " + id, () => _peers.TrueForAll(p =>
                p == departed || p.CurrentSessionOwner == id && p.LocalClient.IsSessionOwner == (p == next) &&
                State(p) != null && State(p).OwnerClientId == id && State(p).HasAuthority == (p == next)));
        }

        [UnityTest]
        public IEnumerator HandoffBeforeExit() => RunHandoff(false);

        [UnityTest]
        public IEnumerator ExitBeforeHandoff() => RunHandoff(true);

        private IEnumerator RunHandoff(bool disconnectFirst) {
            _prefab = new GameObject("HOP QA player state");
            Object.DontDestroyOnLoad(_prefab);
            var net = _prefab.AddComponent<NetworkObject>();
            _prefab.AddComponent<MatchPlayerStateProxy>();
            var hash = typeof(NetworkObject).GetField("GlobalObjectIdHash",
                BindingFlags.Instance | BindingFlags.NonPublic);
            Assert.That(hash, Is.Not.Null);
            hash.SetValue(net, 0x51A7E124u);

#if UNITY_EDITOR
            _ballPrefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Player Assets/Hopball/Hopball.prefab");
            Assert.That(_ballPrefab, Is.Not.Null);
#endif
            var port = FreePort();
            var service = Peer("DA service", port);
            var first = Peer("First owner", port);
            var next = Peer("Next owner", port);
            Assert.That(service.StartHost(), Is.True);
            Assert.That(service.DAHost, Is.True);
            Assert.That(first.StartClient(), Is.True);
            yield return Until("first peer connected", () => first.IsConnectedClient);
            Assert.That(next.StartClient(), Is.True);
            yield return Until("three local DA peers", () => first.IsConnectedClient &&
                next.IsConnectedClient && _peers.TrueForAll(p => p.ConnectedClientsIds.Count == 3));

            var instance = Object.Instantiate(_prefab);
            var original = instance.GetComponent<MatchPlayerStateProxy>();
            // Suppress the process-wide registry for this synthetic player.
            original.InitializeBeforeSpawn(ulong.MaxValue);
            original.ugsId.Reset("local-qa");
            original.NetworkObject.Spawn();
            _objectId = original.NetworkObjectId;
            Assert.That(original.TryAssignTeam(SpawnPoint.Team.TeamB), Is.True);
            original.hillPoints.Value = 7;
            yield return Until("initial team and hill score", () => _peers.TrueForAll(p =>
                State(p) != null && State(p).teamId.Value == (int)SpawnPoint.Team.TeamB &&
                State(p).hillPoints.Value == 7));
#if UNITY_EDITOR
            var ballObject = Object.Instantiate(_ballPrefab).GetComponent<NetworkObject>();
            ballObject.Spawn();
            _ballId = ballObject.NetworkObjectId;
            yield return Until("HOPball spawned", () => _peers.TrueForAll(p => Ball(p) != null));
#endif
            yield return Promote(first);

            _weapon = ScriptableObject.CreateInstance<WeaponData>();
            var source = State(first);
            var ammo = new WeaponAmmoAuthority(() => source);
            source.equippedWeaponIndex.Value = 2;
            ammo.UpdateServerAmmo(2, 4, _ => _weapon, _ => 30);
            Assert.That(ammo.RegisterServerShot(2, 11, source.ServerMilliseconds / 1000d, 1f, 0f,
                _ => _weapon, _ => 30, out var reason), Is.True, reason);
            source.ReloadWeaponIndex.Value = 2;
            source.isTagged.Value = true;
            source.TagTime.Value = source.TagTime.Value.SetRunning(true, source.ServerMilliseconds);
            yield return Until("reload, tag clock and shot replication", () => _peers.TrueForAll(p =>
                State(p).ReloadWeaponIndex.Value == 2 && State(p).isTagged.Value &&
                State(p).TaggedMilliseconds > 0 && State(p).ReadMagazine(2, 30).Ammo == 3));
#if UNITY_EDITOR
            yield return Until("first owner has HOPball authority", () => Ball(first).HasAuthority);
            EquipBall(first);
            var due = BallField<double>(Ball(first), "_nextDrainAt").Value;
            var energy = BallField<float>(Ball(first), "_networkEnergy").Value;
            Assert.That(due, Is.GreaterThan(first.ServerTime.Time));
            yield return Until("held ball and deadline replicated", () => _peers.TrueForAll(p =>
                Ball(p).HolderId == service.LocalClientId && BallField<double>(Ball(p), "_nextDrainAt").Value == due));
#endif
            var before = State(next).TaggedMilliseconds;
            if(!disconnectFirst) {
                yield return Promote(next);
                Assert.That(source.TryAssignTeam(SpawnPoint.Team.TeamA), Is.False);
            }
            first.Shutdown(disconnectFirst);
            yield return Until("first owner disconnected", () => !first.IsListening &&
                service.ConnectedClients.Count == 2 && next.ConnectedClientsIds.Count == 2);
            // Local DAHost has no cloud election. Request promotion through NGO only
            // after both survivors have observed the previous owner's departure.
            if(disconnectFirst) yield return Promote(next, first);

#if UNITY_EDITOR
            yield return Until("new owner has HOPball authority", () => Ball(next) != null && Ball(next).HasAuthority);
            var inherited = Ball(next);
            Assert.That(inherited.HolderId, Is.EqualTo(service.LocalClientId));
            Assert.That(BallField<double>(inherited, "_nextDrainAt").Value, Is.EqualTo(due));
            yield return Until("one energy tick on both surviving peers", () =>
                BallField<float>(inherited, "_networkEnergy").Value == energy - 1f &&
                BallField<float>(Ball(service), "_networkEnergy").Value == energy - 1f);
            Assert.That(BallField<double>(inherited, "_nextDrainAt").Value, Is.EqualTo(due + 2d));
#endif
            var current = State(next);
            Assert.That(current, Is.Not.Null);
            Assert.That(current.HasAuthority, Is.True);
            Assert.That(current.teamId.Value, Is.EqualTo((int)SpawnPoint.Team.TeamB));
            Assert.That(current.hillPoints.Value, Is.EqualTo(7));
            Assert.That(current.isTagged.Value, Is.True);
            Assert.That(current.TaggedMilliseconds, Is.GreaterThanOrEqualTo(before));
            Assert.That(current.ReloadWeaponIndex.Value, Is.EqualTo(2));
            Assert.That(current.equippedWeaponIndex.Value, Is.EqualTo(2));
            var recovered = new WeaponAmmoAuthority(() => current);
            Assert.That(recovered.GetServerAmmo(2, _ => _weapon, _ => 30), Is.EqualTo(3));
            Assert.That(recovered.RegisterServerShot(2, 11, current.ServerMilliseconds / 1000d, 2f, 0f,
                _ => _weapon, _ => 30, out reason), Is.False);
            Assert.That(reason, Is.EqualTo("duplicate shot"));
            recovered.UpdateServerAmmo(2, 30, _ => _weapon, _ => 30);
            current.ReloadWeaponIndex.Value = -1;
            current.hillPoints.Value++;
            yield return Until("new owner writes reach the surviving observer", () =>
                original.ReadMagazine(2, 30).Ammo == 30 && original.ReloadWeaponIndex.Value == -1 &&
                original.hillPoints.Value == 8);
        }

        [UnityTearDown]
        public IEnumerator Cleanup() {
            for(var i = _peers.Count - 1; i >= 0; i--) {
                var peer = _peers[i];
                if(peer != null && peer.IsListening) peer.Shutdown(true);
            }
            yield return null;
            foreach(var peer in _peers) if(peer != null) Object.DestroyImmediate(peer.gameObject);
            _peers.Clear();
            if(_prefab != null) Object.DestroyImmediate(_prefab);
            if(_weapon != null) Object.DestroyImmediate(_weapon);
        }
    }
}
