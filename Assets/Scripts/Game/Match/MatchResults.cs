using System.Collections.Generic;
using System.Linq;
using Unity.Netcode;
using Team = Game.Match.SpawnPoint.Team;

namespace Game.Match {
    // Team kills belong to the match, even after the scorer's network object despawns.
    public struct TeamKillScore : INetworkSerializeByMemcpy {
        public int TeamA;
        public int TeamB;

        public TeamKillScore WithKill(Team team) {
            var next = this;
            if(team == Team.TeamA) next.TeamA++;
            if(team == Team.TeamB) next.TeamB++;
            return next;
        }
    }

    public static class MatchResults {
        public sealed class Entry {
            public ulong ClientId;
            public string Name;
            public Team TeamId;
            public int Kills;
            public float Damage;
            public long TaggedMilliseconds;
            public int Tags;
            public int HillPoints;
            public float AverageSpeed;
        }

        public enum Outcome { Draw, Win, Loss }

        public struct Award : INetworkSerializeByMemcpy {
            public ulong ClientId;
            public int Placement;
            public Outcome Result;
            public float AverageSpeed;
        }

        // Keep the display order and the awards together, even if a player leaves during the fade.
        public static (Entry[] podium, Award[] awards) Resolve(string mode, IEnumerable<Entry> players,
            int teamAScore, int teamBScore) {
            var tag = mode == "Gun Tag";
            var teams = mode is "Team Deathmatch" or "Hopball" or "KOTH";
            var ranked = (mode switch {
                "Gun Tag" => players.OrderBy(p => p.TaggedMilliseconds).ThenByDescending(p => p.Tags),
                "KOTH" => players.OrderByDescending(p => p.HillPoints).ThenByDescending(p => p.Kills)
                    .ThenByDescending(p => p.Damage),
                _ => players.OrderByDescending(p => p.Kills).ThenByDescending(p => p.Damage)
            }).ToArray();

            var winner = teamAScore == teamBScore ? Team.None : teamAScore > teamBScore ? Team.TeamA : Team.TeamB;
            var awards = new Award[ranked.Length];
            var place = 0;
            for(var i = 0; i < ranked.Length; i++) {
                var player = ranked[i];
                var tied = i > 0 && (tag
                    ? player.TaggedMilliseconds == ranked[i - 1].TaggedMilliseconds && player.Tags == ranked[i - 1].Tags
                    : (mode != "KOTH" || player.HillPoints == ranked[i - 1].HillPoints) &&
                      player.Kills == ranked[i - 1].Kills && player.Damage == ranked[i - 1].Damage);
                if(!tied) place = i + 1;

                var outcome = place == 1 ? Outcome.Win : Outcome.Loss;
                if(teams) {
                    outcome = winner == Team.None || player.TeamId == Team.None ? Outcome.Draw
                        : player.TeamId == winner ? Outcome.Win : Outcome.Loss;
                }
                awards[i] = new Award {
                    ClientId = player.ClientId, Placement = teams ? 0 : place,
                    Result = outcome, AverageSpeed = player.AverageSpeed
                };
            }
            return (ranked.Take(3).ToArray(), awards);
        }
    }
}
