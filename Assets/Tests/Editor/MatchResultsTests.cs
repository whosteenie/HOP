using System.Linq;
using Events;
using Game.Match;
using NUnit.Framework;
using static Game.Match.MatchResults;
using Team = Game.Match.SpawnPoint.Team;

namespace Tests.Editor {
    public class MatchResultsTests {
#if UNITY_EDITOR
        [Test]
        public void AlreadyActiveSnapshotStartsLocallyOnceEvenWithFollowupTransition() {
            var go = new UnityEngine.GameObject("MatchTimerLateJoinTest");
            go.SetActive(false);
            var timer = go.AddComponent<MatchTimerManager>();
            var starts = 0;
            void CountStart(MatchStartedEvent _) => starts++;
            const System.Reflection.BindingFlags flags =
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance;
            void Publish(string method, MatchLifecycleState state) {
                var publisher = typeof(MatchTimerManager).GetMethod(method, flags);
                Assert.That(publisher, Is.Not.Null);
                publisher.Invoke(timer, new object[] { state });
            }

            EventBus.Subscribe<MatchStartedEvent>(CountStart);
            try {
                Publish("PublishInitialUiFromState", MatchLifecycleState.Countdown);
                Assert.That(starts, Is.Zero);
                Publish("PublishInitialUiFromState", MatchLifecycleState.Active);
                Assert.That(starts, Is.EqualTo(1));
                Publish("PublishStateEntryEvents", MatchLifecycleState.Active);
                Assert.That(starts, Is.EqualTo(1));
            } finally {
                EventBus.Unsubscribe<MatchStartedEvent>(CountStart);
                UnityEngine.Object.DestroyImmediate(go);
            }
        }
#endif

        [TestCase(MatchLifecycleState.Initializing, false)]
        [TestCase(MatchLifecycleState.WaitingForPlayers, false)]
        [TestCase(MatchLifecycleState.Countdown, false)]
        [TestCase(MatchLifecycleState.Active, true)]
        [TestCase(MatchLifecycleState.PostMatch, false)]
        public void OnlyAnActiveMatchCanEnd(MatchLifecycleState from, bool allowed) {
            Assert.That(MatchTimerManager.IsValidTransition(from, MatchLifecycleState.PostMatch), Is.EqualTo(allowed));
        }

        [TestCase(10, 8, 17, Outcome.Win, Outcome.Loss)]
        [TestCase(10, 6, 17, Outcome.Loss, Outcome.Win)]
        [TestCase(10, 7, 17, Outcome.Draw, Outcome.Draw)]
        public void TeamDeathmatchUsesTeamTotals(int a1, int a2, int b, Outcome expectedA, Outcome expectedB) {
            var players = new[] {
                new Entry { ClientId = 1, TeamId = Team.TeamA, Kills = a1 },
                new Entry { ClientId = 2, TeamId = Team.TeamA, Kills = a2 },
                new Entry { ClientId = 3, TeamId = Team.TeamB, Kills = b }
            };
            var score = new TeamKillScore();
            foreach(var player in players) {
                for(var i = 0; i < player.Kills; i++) score = score.WithKill(player.TeamId);
            }
            var result = Resolve("Team Deathmatch", players, score.TeamA, score.TeamB);
            foreach(var award in result.awards) {
                Assert.That(award.Result, Is.EqualTo(award.ClientId == 3 ? expectedB : expectedA));
                Assert.That(award.Placement, Is.Zero);
            }
        }

        [Test]
        public void DisconnectDoesNotEraseEarnedKillsOrAwardAbsentPlayer() {
            var score = new TeamKillScore();
            for(var i = 0; i < 35; i++) score = score.WithKill(Team.TeamA);
            for(var i = 0; i < 32; i++) score = score.WithKill(Team.TeamB);
            // The teammate who scored the other 25 kills has left.
            var remaining = new[] {
                new Entry { ClientId = 1, TeamId = Team.TeamA, Kills = 10 },
                new Entry { ClientId = 2, TeamId = Team.TeamB, Kills = 32 }
            };
            var result = Resolve("Team Deathmatch", remaining, score.TeamA, score.TeamB);
            Assert.That(result.awards.Length, Is.EqualTo(2));
            Assert.That(result.awards.Single(a => a.Result == Outcome.Win).ClientId, Is.EqualTo(1UL));
            Assert.That(score.WithKill(Team.None), Is.EqualTo(score));
        }

        [Test]
        public void TagIntervalsAccumulateWithoutOneSecondSampling() {
            var clock = new TagClock().SetRunning(true, 990).SetRunning(false, 1010);
            Assert.That(clock.Elapsed(2000), Is.EqualTo(20));
            clock = clock.SetRunning(true, 3010);
            Assert.That(clock.Elapsed(3990), Is.EqualTo(1000));
            clock = clock.SetRunning(false, 3990);
            Assert.That(clock.Elapsed(9000), Is.EqualTo(1000));
        }

        [Test]
        public void TagPenaltyAndReductionPreserveFractionsAndClampAtZero() {
            var clock = new TagClock().SetRunning(true, 100).SetRunning(false, 540);
            clock = clock.Adjust(25, 700).Adjust(-1, 800);
            Assert.That(clock.Elapsed(900), Is.EqualTo(24440));
            Assert.That(clock.Adjust(-25, 1000).Elapsed(1000), Is.Zero);
        }

        [Test]
        public void SubsecondTagDifferenceTakesPrecedenceOverTagCount() {
            var players = new[] {
                new Entry { ClientId = 0, TaggedMilliseconds = 1999, Tags = 9 },
                new Entry { ClientId = 1, TaggedMilliseconds = 1001, Tags = 0 }
            };
            var result = Resolve("Gun Tag", players, 0, 0);
            Assert.That(result.podium[0].ClientId, Is.EqualTo(1UL));
            Assert.That(result.awards.Single(a => a.Result == Outcome.Win).ClientId, Is.EqualTo(1UL));
        }

        [Test]
        public void HillPodiumRewardsScoringThenKillsThenDamageWithoutChangingTeamWin() {
            var players = new[] {
                new Entry { ClientId = 1, TeamId = Team.TeamA, Kills = 12 },
                new Entry { ClientId = 2, TeamId = Team.TeamB, HillPoints = 5 },
                new Entry { ClientId = 3, TeamId = Team.TeamA, HillPoints = 4, Kills = 1, Damage = 20 },
                new Entry { ClientId = 4, TeamId = Team.TeamA, HillPoints = 4, Kills = 1, Damage = 30 },
                new Entry { ClientId = 5, TeamId = Team.TeamA, HillPoints = 4, Damage = 90 }
            };
            var result = Resolve("KOTH", players, 9, 5);
            Assert.That(result.podium.Select(p => p.ClientId), Is.EqualTo(new ulong[] { 2, 4, 3 }));
            Assert.That(result.awards.Single(a => a.ClientId == 2).Result, Is.EqualTo(Outcome.Loss));
            Assert.That(Resolve("Team Deathmatch", players, 9, 5).podium[0].ClientId, Is.EqualTo(1UL));
        }

        [TestCase("Hopball", 9, 5, Outcome.Win)]
        [TestCase("Hopball", 4, 7, Outcome.Loss)]
        [TestCase("Hopball", 3, 3, Outcome.Draw)]
        [TestCase("KOTH", 21, 20, Outcome.Win)]
        [TestCase("KOTH", 20, 21, Outcome.Loss)]
        [TestCase("KOTH", 20, 20, Outcome.Draw)]
        public void ObjectiveScoreOverridesKills(string mode, int a, int b, Outcome expected) {
            var players = new[] {
                new Entry { ClientId = 1, TeamId = Team.TeamA, Kills = 0 },
                new Entry { ClientId = 2, TeamId = Team.TeamB, Kills = 99 }
            };
            var result = Resolve(mode, players, a, b);
            Assert.That(result.awards.Single(x => x.ClientId == 1).Result, Is.EqualTo(expected));
        }

        [TestCase("Deathmatch")]
        [TestCase("Gun Tag")]
        public void PodiumAndAwardsUseTheSameTiebreakers(string mode) {
            var players = new[] {
                new Entry { ClientId = 0, Kills = 10, Damage = 10, TaggedMilliseconds = 5, Tags = 3 },
                new Entry { ClientId = 1, Kills = 9, Damage = 99, TaggedMilliseconds = 6, Tags = 9 },
                new Entry { ClientId = 2, Kills = 10, Damage = 20, TaggedMilliseconds = 5, Tags = 4 }
            };
            var result = Resolve(mode, players, 0, 0);
            Assert.That(result.podium.Select(p => p.ClientId), Is.EqualTo(new ulong[] { 2, 0, 1 }));
            Assert.That(result.awards.Single(x => x.Result == Outcome.Win).ClientId, Is.EqualTo(2UL));
            Assert.That(result.awards.Select(x => x.Placement), Is.EqualTo(new[] { 1, 2, 3 }));
        }

        [TestCase("Deathmatch")]
        [TestCase("Gun Tag")]
        public void ExactTiesShareRankAndWinRegardlessOfId(string mode) {
            var players = new[] {
                new Entry { ClientId = 10, Kills = 1 }, new Entry { ClientId = 0, Kills = 1 },
                new Entry { ClientId = 3, TaggedMilliseconds = 2 }, new Entry { ClientId = 4, TaggedMilliseconds = 2 }
            };
            var result = Resolve(mode, players, 0, 0);
            Assert.That(result.awards.Select(x => x.Placement), Is.EqualTo(new[] { 1, 1, 3, 3 }));
            Assert.That(result.awards.Count(x => x.Result == Outcome.Win), Is.EqualTo(2));
            Assert.That(result.podium.Length, Is.EqualTo(3));
        }
    }
}
