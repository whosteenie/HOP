namespace Game.Hopball {
    // The ball object is reused. An earlier drop must not finish against a later pickup,
    // even when the same player has picked it back up.
    public sealed class HopballPossession {
        private uint _generation;
        private bool _dropping;

        public void Reset() {
            _generation++;
            _dropping = false;
        }

        public bool TryStartDrop(ulong requester, ulong? holder, out uint generation) {
            generation = _generation;
            if(_dropping || holder != requester) return false;
            _dropping = true;
            return true;
        }

        public bool CanFinishDrop(uint generation, ulong requester, ulong? holder) =>
            _dropping && _generation == generation && holder == requester;
    }
}
