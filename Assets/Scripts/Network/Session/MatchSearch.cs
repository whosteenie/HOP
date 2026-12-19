using System;
using System.Threading;

namespace Network.Session {
    // One owner per quick-play attempt. All transitions run on the Unity thread.
    public sealed class MatchSearch {
        private CancellationTokenSource _current;
        public string TicketId { get; private set; }

        public CancellationToken Begin(CancellationToken lifetime) {
            if(_current != null || TicketId != null) throw new InvalidOperationException("Cancel the previous search first.");
            _current = CancellationTokenSource.CreateLinkedTokenSource(lifetime);
            return _current.Token;
        }

        // UGS ticket creation can complete after cancellation, even after a new search starts.
        public bool AcceptTicket(CancellationToken attempt, string ticketId, Action<string> delete) {
            if(_current == null || _current.Token != attempt || attempt.IsCancellationRequested) {
                if(!string.IsNullOrEmpty(ticketId)) delete(ticketId);
                return false;
            }
            TicketId = ticketId;
            return true;
        }

        public void Cancel(Action<string> delete) {
            var source = _current;
            var id = TicketId;
            _current = null;
            TicketId = null;
            source?.Cancel();
            source?.Dispose();
            if(!string.IsNullOrEmpty(id)) delete(id);
        }

        public void Finish(CancellationToken attempt) {
            if(_current == null || _current.Token != attempt) return;
            _current.Dispose();
            _current = null;
        }
    }
}
