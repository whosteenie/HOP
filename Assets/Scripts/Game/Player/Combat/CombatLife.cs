using System.Collections.Generic;
using Events;

namespace Game.Player.Combat {
    public enum RespawnStep { None, Prepare, Teleport, Complete }

    // Only the current authority advances this clock. A promoted peer can recover
    // a replicated death even if it never received the original death RPC.
    public sealed class RespawnClock {
        private RespawnStep _next;
        private float _due;

        public void Reset() => _next = RespawnStep.None;

        public RespawnStep Tick(float now, bool dead, bool postMatch) {
            if(!dead || postMatch) {
                Reset();
                return RespawnStep.None;
            }

            if(_next == RespawnStep.None) {
                _next = RespawnStep.Prepare;
                _due = now + 3f;
            }

            if(now < _due) return RespawnStep.None;
            var step = _next;
            switch(step) {
                case RespawnStep.Prepare:
                    _next = RespawnStep.Teleport;
                    _due = now + 0.65f; // Fade plus network buffer
                    break;
                case RespawnStep.Teleport:
                    _next = RespawnStep.Complete;
                    _due = now + 0.5f;
                    break;
                case RespawnStep.Complete:
                    _due = float.PositiveInfinity; // Wait for the health reset.
                    break;
            }
            return step;
        }
    }

    public sealed class KillProgression {
        private int _streak;
        public void Reset() => _streak = 0;

        public PlayerKillProgressionEvent Kill(ulong owner, float speed, bool grounded, string weaponId) =>
            new(owner, speed, grounded, weaponId, ++_streak, 100);
    }

    public sealed class LifeAssists {
        private readonly Dictionary<ulong, (float Damage, float LastHit)> _hits = new();

        public void Record(ulong attacker, float damage, float now) {
            _hits.TryGetValue(attacker, out var hit);
            _hits[attacker] = (hit.Damage + damage, now);
        }

        public IEnumerable<ulong> Eligible(ulong killer, float now) {
            foreach(var hit in _hits) {
                if(hit.Key != killer && now - hit.Value.LastHit <= 10f && hit.Value.Damage >= 1f)
                    yield return hit.Key;
            }
        }

        public void Clear() => _hits.Clear();
    }
}
