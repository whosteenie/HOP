using Game.Hopball;
using Game.Player.Combat;
using NUnit.Framework;

namespace Tests.Editor {
    public class CombatLifeTests {
        [Test]
        public void RepeatedUpdatesCannotStartTwoRespawns() {
            var clock = new RespawnClock();
            Assert.That(clock.Tick(0, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(2.99f, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(3, true, false), Is.EqualTo(RespawnStep.Prepare));
            Assert.That(clock.Tick(3.1f, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(3.65f, true, false), Is.EqualTo(RespawnStep.Teleport));
            Assert.That(clock.Tick(4, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(4.16f, true, false), Is.EqualTo(RespawnStep.Complete));
            Assert.That(clock.Tick(12, true, false), Is.EqualTo(RespawnStep.None));
        }

        [TestCase(0)]
        [TestCase(1)]
        [TestCase(2)]
        public void PostMatchCancelsEachRespawnStage(int stage) {
            var clock = new RespawnClock();
            clock.Tick(0, true, false);
            if(stage >= 1) clock.Tick(3, true, false);
            if(stage >= 2) clock.Tick(3.7f, true, false);
            Assert.That(clock.Tick(5, true, true), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(9, false, true), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(12, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(15, true, false), Is.EqualTo(RespawnStep.Prepare));
        }

        [Test]
        public void PromotionRecoversReplicatedDeathWithoutReusingOldTeleport() {
            var clock = new RespawnClock();
            clock.Tick(0, true, false);
            clock.Tick(3, true, false);
            clock.Reset();
            Assert.That(clock.Tick(4, true, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(7, true, false), Is.EqualTo(RespawnStep.Prepare));
            Assert.That(clock.Tick(8, false, false), Is.EqualTo(RespawnStep.None));
            Assert.That(clock.Tick(9, true, false), Is.EqualTo(RespawnStep.None));
        }

        [Test]
        public void ShooterProgressionIsIndependentAndResetsOnDeath() {
            var shooter = new KillProgression();
            var other = new KillProgression();
            var kill = shooter.Kill(7, 21f, false, "rifle");
            Assert.That(kill.KillerClientId, Is.EqualTo(7UL));
            Assert.That(kill.KillerSpeed, Is.EqualTo(21f));
            Assert.That(kill.IsGrounded, Is.False);
            Assert.That(kill.WeaponId, Is.EqualTo("rifle"));
            Assert.That(other.Kill(9, 0, true, "other").KillStreak, Is.EqualTo(1));
            Assert.That(shooter.Kill(7, 0, true, "other").KillStreak, Is.EqualTo(2));
            shooter.Reset();
            Assert.That(shooter.Kill(7, 0, true, "rifle").KillStreak, Is.EqualTo(1));
        }

        [Test]
        public void PreviousLifeDamageDoesNotAwardAnAssistWithinTimeout() {
            var assists = new LifeAssists();
            assists.Record(1, 10, 0);
            assists.Clear();
            assists.Record(2, 20, 5);
            assists.Record(3, 80, 6);
            Assert.That(assists.Eligible(3, 6), Is.EquivalentTo(new ulong[] { 2 }));
        }

        [Test]
        public void OnlyRecentContributorsMeetingDamageThresholdQualify() {
            var assists = new LifeAssists();
            assists.Record(1, 30, 0);
            assists.Record(2, 0.5f, 1);
            assists.Record(2, 0.5f, 1);
            assists.Record(3, 0.5f, 10);
            Assert.That(assists.Eligible(4, 11), Is.EquivalentTo(new ulong[] { 2 }));
        }

        [Test]
        public void LosingPickupCannotDropWinnersBallOrBlockRealDrop() {
            var possession = new HopballPossession();
            Assert.That(possession.TryStartDrop(2, 0, out _), Is.False);
            Assert.That(possession.TryStartDrop(0, null, out _), Is.False);
            Assert.That(possession.TryStartDrop(0, 0, out var id), Is.True);
            Assert.That(possession.TryStartDrop(0, 0, out _), Is.False);
            Assert.That(possession.CanFinishDrop(id, 0, 0), Is.True);
        }

        [Test]
        public void InFlightDropCannotAffectLaterPossessionEvenForSameHolder() {
            var possession = new HopballPossession();
            Assert.That(possession.TryStartDrop(7, 7, out var old), Is.True);
            Assert.That(possession.CanFinishDrop(old, 7, 4), Is.False);
            Assert.That(possession.CanFinishDrop(old, 7, null), Is.False);
            possession.Reset();
            Assert.That(possession.TryStartDrop(7, 7, out var current), Is.True);
            Assert.That(possession.CanFinishDrop(old, 7, 7), Is.False);
            Assert.That(possession.CanFinishDrop(current, 7, 7), Is.True);
        }
    }
}
