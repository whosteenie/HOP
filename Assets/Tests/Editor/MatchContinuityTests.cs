using System.Collections.Generic;
#if UNITY_EDITOR
using Unity.Collections;
using Unity.Netcode;
#endif
using Game.Match;
using Unity.Services.Lobbies.Models;
using LobbyPlayer = Unity.Services.Lobbies.Models.Player;
using Network.Session;
using NUnit.Framework;

namespace Tests.Editor {
    public class MatchContinuityTests {
        [Test]
        public void HopballPromotionPreservesFractionalIntervalAndCatchesUpOnlyDuePoints() {
            const double due = 102d;
            Assert.That(Game.Hopball.HopballController.DueEnergyTicks(due, 101.9d, 10), Is.Zero);
            Assert.That(Game.Hopball.HopballController.DueEnergyTicks(due, 102d, 10), Is.EqualTo(1));
            Assert.That(Game.Hopball.HopballController.DueEnergyTicks(due, 104.1d, 10), Is.EqualTo(2));
            Assert.That(Game.Hopball.HopballController.DueEnergyTicks(due, 110d, 1), Is.EqualTo(1));
            Assert.That(Game.Hopball.HopballController.DueEnergyTicks(-1d, 110d, 1), Is.Zero);
        }

#if UNITY_EDITOR
        [Test]
        public void UnchangedIdentityResendRepairsAnObserverWithSpawnDefaults() {
            NetworkVariableSerializationTypedInitializers.InitializeSerializer_FixedString<FixedString64Bytes>();
            NetworkVariableSerializationTypedInitializers.InitializeSerializer_FixedString<FixedString128Bytes>();
            var source = new UnityEngine.GameObject("Identity source");
            var observer = new UnityEngine.GameObject("Late observer");
            try {
                var sender = source.AddComponent<MatchPlayerStateProxy>();
                var receiver = observer.AddComponent<MatchPlayerStateProxy>();
                // ReadField sets both the current and previous values. A normal string
                // delta from this sender has zero changed bytes.
                using var initial = new FastBufferWriter(256, Allocator.Temp);
                initial.WriteValueSafe(new FixedString64Bytes("Test player"));
                initial.WriteValueSafe(new FixedString128Bytes("test-id"));
                using var baseline = new FastBufferReader(initial, Allocator.Temp);
                sender.playerName.ReadField(baseline);
                sender.ugsId.ReadField(baseline);

                var changes = 0;
                receiver.playerName.OnValueChanged += (_, _) => changes++;
                for(var pass = 0; pass < 2; pass++) {
                    using var writer = new FastBufferWriter(256, Allocator.Temp);
                    sender.playerName.WriteDelta(writer);
                    sender.ugsId.WriteDelta(writer);
                    using var reader = new FastBufferReader(writer, Allocator.Temp);
                    receiver.playerName.ReadDelta(reader, false);
                    receiver.ugsId.ReadDelta(reader, false);
                    Assert.That(receiver.playerName.Value.ToString(), Is.EqualTo("Test player"));
                    Assert.That(receiver.ugsId.Value.ToString(), Is.EqualTo("test-id"));
                }
                Assert.That(changes, Is.EqualTo(1));
            } finally {
                UnityEngine.Object.DestroyImmediate(observer);
                UnityEngine.Object.DestroyImmediate(source);
            }
        }
#endif

        [TestCase(102, 105, 200, false)]
        [TestCase(105, 105, 200, true)]
        [TestCase(116, 105, 200, true)]
        [TestCase(201, 105, 200, false)]
        [TestCase(200, 105, 200, false)]
        [TestCase(116, 105, 0, true)]
        [TestCase(116, -1, 0, false)]
        public void PromotionUsesOriginalDeadline(double now, double startAt, double endAt, bool allowed) {
            Assert.That(GunTagRoster.CanAssignAt(now, startAt, endAt), Is.EqualTo(allowed));
        }

        [Test]
        public void OnlyTaggedPlayerLeavesAndSurvivorIsSelected() {
            var roster = new GunTagRoster();
            roster.Add(1, true);
            roster.Add(2, false);
            roster.Add(3, false);
            Assert.That(roster.RequiredChange(1), Is.Zero);

            roster.Clear();
            roster.Add(2, false);
            roster.Add(3, false);
            Assert.That(roster.RequiredChange(1), Is.EqualTo(1));
            Assert.That(roster.TakeCandidate(true, (min, max) => max - 1), Is.EqualTo(3UL));
            Assert.That(roster.RequiredChange(1), Is.Zero);
        }

        [Test]
        public void PromotionPreservesExistingTagsAndFillsDistinctVacancies() {
            var roster = new GunTagRoster();
            roster.Add(1, true);
            roster.Add(1, true);
            roster.Add(2, false);
            roster.Add(3, false);
            roster.Add(4, false);
            Assert.That(roster.Count, Is.EqualTo(4));
            Assert.That(roster.RequiredChange(1), Is.Zero);
            Assert.That(roster.RequiredChange(3), Is.EqualTo(2));
            Assert.That(roster.TakeCandidate(true, (min, max) => min), Is.EqualTo(2UL));
            Assert.That(roster.TakeCandidate(true, (min, max) => min), Is.EqualTo(3UL));
            Assert.That(roster.RequiredChange(3), Is.Zero);
        }

        [Test]
        public void ShrinkingRosterLeavesATargetAndGrowingRosterRestoresConfiguredCount() {
            var roster = new GunTagRoster();
            roster.Add(1, true);
            roster.Add(2, true);
            Assert.That(roster.RequiredChange(2), Is.EqualTo(-1));
            roster.TakeCandidate(false, (min, max) => min);
            Assert.That(roster.RequiredChange(2), Is.Zero);
            roster.Add(3, false);
            Assert.That(roster.RequiredChange(2), Is.EqualTo(1));
        }

        [Test]
        public void EmptyAndSoloRostersKeepOriginalRules() {
            var roster = new GunTagRoster();
            Assert.That(roster.RequiredChange(2), Is.Zero);
            roster.Add(0, false);
            Assert.That(roster.RequiredChange(2), Is.EqualTo(1));
            Assert.That(roster.TakeCandidate(true, (min, max) => min), Is.Zero);
            Assert.That(roster.RequiredChange(2), Is.Zero);
        }

        private static LobbyPlayer Member(string id, string ready) =>
            new(id, data: new Dictionary<string, PlayerDataObject> {
                ["readyToLoad"] = new PlayerDataObject(PlayerDataObject.VisibilityOptions.Member, ready)
            });

        [Test]
        public void PartySubscriptionSnapshotRecoversThirdMemberWhoJoinedDuringSubscribe() {
            var joined = new Lobby(id: "party", version: 2, players: new List<LobbyPlayer> {
                new("host"), new("P2")
            });
            var subscribed = new Lobby(id: "party", version: 3, players: new List<LobbyPlayer> {
                new("host"), new("P2"), new("P3")
            });
            Assert.That(SessionMatchLobby.CanAcceptPartyRoster(joined, subscribed, "party", 0, "P2"), Is.True);
            Assert.That(SessionMatchLobby.CanAcceptPartyRoster(subscribed, joined, "party", 0, "P2"), Is.False);
            Assert.That(SessionMatchLobby.ApplyContiguousChange(subscribed, 3, _ => Assert.Fail("Duplicate join")),
                Is.SameAs(subscribed));
        }

        [TestCase("party", "solo", 12, 0, "P2", false)]
        [TestCase("solo", "party", 12, 0, "P2", false)]
        [TestCase("party", "party", 3, 4, "P2", false)]
        [TestCase("party", "party", 4, 4, "P2", true)]
        [TestCase("party", "party", 4, 0, "removed", false)]
        [TestCase("party", "party", 2, 0, "P2", true)]
        public void PartyRefreshMustMatchMembershipAndCoverMissedChanges(string current, string received,
            int version, int required, string local, bool expected) {
            var before = new Lobby(id: current, version: 2);
            var after = new Lobby(id: received, version: version, players: new List<LobbyPlayer> {
                new("host"), new("P2"), new("P3")
            });
            Assert.That(SessionMatchLobby.CanAcceptPartyRoster(before, after, "party", required, local),
                Is.EqualTo(expected));
        }

        [Test]
        public void FailedLobbyPatchCannotLeakPartialReadinessOrPlayerRemoval() {
            var lobby = new Lobby(id: "A", version: 4, players: new List<LobbyPlayer> {
                Member("host", "1"), Member("second", "0")
            });
            Assert.Throws<System.ArgumentOutOfRangeException>(() =>
                SessionMatchLobby.ApplyContiguousChange(lobby, 5, copy => {
                    copy.Players[1].Data["readyToLoad"] = Member("second", "1").Data["readyToLoad"];
                    copy.Players.RemoveAt(0);
                    copy.Players.Insert(2, Member("third", "1"));
                }));
            Assert.That(lobby.Players.Count, Is.EqualTo(2));
            Assert.That(lobby.Players[1].Data["readyToLoad"].Value, Is.EqualTo("0"));
            Assert.That(lobby.Version, Is.EqualTo(4));
        }

        [Test]
        public void MissingJoinEventRequiresSnapshotBeforeReady() {
            var expected = new List<string> { "host", "second", "third" };
            var lobby = new Lobby(id: "A", version: 4, players: new List<LobbyPlayer> {
                Member("host", "1"), Member("second", "1")
            });
            Assert.That(SessionMatchLobby.AreAllExpectedPlayersReady(lobby, expected), Is.False);
            var gap = SessionMatchLobby.ApplyContiguousChange(lobby, 6, _ => Assert.Fail("Skipped join"));
            Assert.That(gap, Is.Null);
            var fresh = new Lobby(id: "A", version: 6, players: new List<LobbyPlayer> {
                Member("third", "1"), Member("second", "1"), Member("host", "1")
            });
            Assert.That(SessionMatchLobby.CanAcceptSnapshot("A", lobby, fresh, false, false), Is.True);
            Assert.That(SessionMatchLobby.AreAllExpectedPlayersReady(fresh, expected), Is.True);
            Assert.That(SessionMatchLobby.ApplyContiguousChange(fresh, 5, _ => Assert.Fail("Stale event")),
                Is.SameAs(fresh));
        }

        [Test]
        public void ContiguousPatchOnlyReleasesWaitForExpectedPlayer() {
            var expected = new List<string> { "host", "second" };
            var lobby = new Lobby(id: "A", version: 1, players: new List<LobbyPlayer> {
                Member("host", "1"), Member("second", "0"), Member("extra", "1")
            });
            var next = SessionMatchLobby.ApplyContiguousChange(lobby, 2, copy => {
                copy.Players[1] = Member("second", "1");
                copy.Version = 2;
            });
            Assert.That(SessionMatchLobby.AreAllExpectedPlayersReady(lobby, expected), Is.False);
            Assert.That(SessionMatchLobby.AreAllExpectedPlayersReady(next, expected), Is.True);
        }

        [TestCase("A", 7, false, true)]
        [TestCase("A", 8, false, true)]
        [TestCase("A", 6, false, false)]
        [TestCase("B", 8, false, false)]
        [TestCase("A", 8, true, false)]
        public void DelayedRefreshCannotRewindOrRestoreDepartedLobby(string currentId, int version,
            bool leaving, bool accepted) {
            var current = new Lobby(id: currentId, version: 7);
            var response = new Lobby(id: "A", version: version);
            Assert.That(SessionMatchLobby.CanAcceptSnapshot("A", current, response, leaving, false),
                Is.EqualTo(accepted));
        }

        [TestCase("A", "A", false, false, true)]
        [TestCase("B", "A", false, false, false)]
        [TestCase(null, "A", false, false, false)]
        [TestCase("A", null, false, false, false)]
        [TestCase("A", "B", false, false, false)]
        [TestCase("A", "A", true, false, false)]
        [TestCase("A", "A", false, true, false)]
        public void OnlyCurrentLobbyAcceptsResponse(string current, string returned, bool leaving, bool shutdown,
            bool expected) {
            Assert.That(SessionMatchLobby.CanApplyLobbyUpdate("A", current, returned, leaving, shutdown),
                Is.EqualTo(expected));
        }
    }
}
