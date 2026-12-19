using System.Collections.Generic;

namespace Game.Match {
    public sealed class GunTagRoster {
        public const double OpeningDelaySeconds = 5d;

        public static bool CanAssignAt(double now, double startAt, double endAt) =>
            startAt >= 0d && now >= startAt && (endAt <= 0d || now < endAt);

        private readonly List<ulong> _tagged = new();
        private readonly List<ulong> _untagged = new();
        public int Count => _tagged.Count + _untagged.Count;

        public void Clear() {
            _tagged.Clear();
            _untagged.Clear();
        }

        public void Add(ulong id, bool tagged) {
            if(_tagged.Contains(id) || _untagged.Contains(id)) return;
            (tagged ? _tagged : _untagged).Add(id);
        }

        // Keep the original solo behavior. In multiplayer leave at least one target.
        public int RequiredChange(int configured) {
            if(Count == 0) return 0;
            var target = System.Math.Clamp(configured, 1, System.Math.Max(1, Count - 1));
            return target - _tagged.Count;
        }

        public ulong TakeCandidate(bool assign, System.Func<int, int, int> chooseIndex) {
            var candidates = assign ? _untagged : _tagged;
            var index = chooseIndex(0, candidates.Count);
            var id = candidates[index];
            candidates.RemoveAt(index);
            (assign ? _tagged : _untagged).Add(id);
            return id;
        }
    }
}
