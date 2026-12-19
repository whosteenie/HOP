using UnityEngine;
using UnityEngine.Serialization;

namespace Game.Progression {
    public enum ChallengeType {
        // Persisted in Unity assets. Retired ID 4 (HypeRank) must stay reserved.
        Kill = 0,
        Win = 1,
        Damage = 2,
        PlayTime = 3,
        SpeedKill = 5,
        AerialKill = 6,
        WallRunChain = 7,
        TagCount = 8,
        HopballDissolve = 9,
        MatchAvgSpeed = 10,
        WeaponKill = 11,
        KillStreak = 12,
        MatchesPlayed = 13,
        Placement = 14
    }

    public static class ChallengeRules {
        public static bool CountsForPlacement(int placement, int top) => placement > 0 && placement <= top;

        public static int NextProgress(ChallengeType type, int current, int amount, int target) {
            var next = type is ChallengeType.WallRunChain or ChallengeType.KillStreak
                ? System.Math.Max(current, amount)
                : current + amount;
            return System.Math.Min(next, target);
        }
    }

    [CreateAssetMenu(fileName = "NewChallenge", menuName = "HOP/Progression/Challenge Definition")]
    public class ChallengeDefinition : ScriptableObject {
        [FormerlySerializedAs("ID")]
        public string id; // Unique ID (e.g., "kill_50_enemies")
        [FormerlySerializedAs("Type")]
        public ChallengeType type;
        [FormerlySerializedAs("DescriptionTemplate")]
        public string descriptionTemplate; // "Get {0} kills"
        public string Description => descriptionTemplate;
        [FormerlySerializedAs("MinTarget")]
        public int minTarget = 10;
        [FormerlySerializedAs("MaxTarget")]
        public int maxTarget = 50;
        [Tooltip("Minimum target when this challenge is generated as a weekly challenge.")]
        public int weeklyMinTarget = 10;
        [Tooltip("Maximum target when this challenge is generated as a weekly challenge.")]
        public int weeklyMaxTarget = 50;
        [FormerlySerializedAs("BaseXPReward")]
        public int baseXpReward = 500;

        [Tooltip("Allow this challenge type to appear in the daily challenge pool.")]
        public bool includeInDaily = true;
        [Tooltip("Allow this challenge type to appear in the weekly challenge pool.")]
        [FormerlySerializedAs("isWeekly")]
        [FormerlySerializedAs("IsWeekly")]
        public bool includeInWeekly;
        
        // Optional filters
        [Tooltip("If Type is WeaponKill, this must match the Weapon Name exactly.")]
        [FormerlySerializedAs("WeaponID")]
        public string weaponID; 

        public int GetMinTarget(bool weeklyVariant) => weeklyVariant ? weeklyMinTarget : minTarget;
        public int GetMaxTarget(bool weeklyVariant) => weeklyVariant ? weeklyMaxTarget : maxTarget;
    }
}
