using System.IO;
using System.Linq;
using Game.Progression;
using NUnit.Framework;

namespace Tests.Editor {
    public class ChallengeRulesTests {
        [TestCase("kill_generic", ChallengeType.Kill)]
        [TestCase("win_match", ChallengeType.Win)]
        [TestCase("kill_speed", ChallengeType.SpeedKill)]
        [TestCase("kill_aerial", ChallengeType.AerialKill)]
        [TestCase("wallrun_chain", ChallengeType.WallRunChain)]
        [TestCase("tag_count", ChallengeType.TagCount)]
        [TestCase("hop_dissolve", ChallengeType.HopballDissolve)]
        [TestCase("weapon_kills", ChallengeType.WeaponKill)]
        [TestCase("kill_rampage", ChallengeType.KillStreak)]
        [TestCase("play_matches_of", ChallengeType.MatchesPlayed)]
        [TestCase("place_top3", ChallengeType.Placement)]
        [TestCase("place_top5", ChallengeType.Placement)]
        public void ProductionAssetMatchesItsRule(string id, ChallengeType expected) {
            var path = $"Assets/Resources/Challenges/{id}.asset";
            var type = File.ReadLines(path).Single(line => line.StartsWith("  type: "));
            Assert.That(int.Parse(type.Split(':')[1]), Is.EqualTo((int)expected));
#if UNITY_EDITOR
            var definition = UnityEditor.AssetDatabase.LoadAssetAtPath<ChallengeDefinition>(path);
            Assert.That(definition.id, Is.EqualTo(id));
            Assert.That(definition.type, Is.EqualTo(expected));
#endif
        }

        [TestCase(ChallengeType.WallRunChain)]
        [TestCase(ChallengeType.KillStreak)]
        public void SeparateChainsOnlyCountTheBestRun(ChallengeType type) {
            var progress = 0;
            foreach(var amount in new[] { 1, 2, 3, 1, 1, 2 })
                progress = ChallengeRules.NextProgress(type, progress, amount, 4);
            Assert.That(progress, Is.EqualTo(3));
            Assert.That(ChallengeRules.NextProgress(type, progress, 5, 4), Is.EqualTo(4));
        }

        [Test]
        public void OrdinaryProgressStillAdds() {
            Assert.That(ChallengeRules.NextProgress(ChallengeType.Kill, 2, 1, 5), Is.EqualTo(3));
        }

        [TestCase(0, 5, false)]
        [TestCase(0, 3, false)]
        [TestCase(-1, 3, false)]
        [TestCase(3, 3, true)]
        [TestCase(4, 3, false)]
        [TestCase(4, 5, true)]
        [TestCase(1, 1, true)]
        public void OnlyRankedPlayersEarnPlacement(int place, int cutoff, bool expected) {
            Assert.That(ChallengeRules.CountsForPlacement(place, cutoff), Is.EqualTo(expected));
        }
    }
}
