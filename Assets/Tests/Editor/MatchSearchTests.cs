using System.Collections.Generic;
using System.Threading;
using Network.Session;
using NUnit.Framework;

namespace Tests.Editor {
    public class MatchSearchTests {
        private MatchSearch _search;
        private List<string> _deleted;

        [SetUp]
        public void SetUp() {
            _search = new MatchSearch();
            _deleted = new List<string>();
        }

        [TearDown]
        public void TearDown() => _search.Cancel(_deleted.Add);

        [Test]
        public void CancelDuringCreationDeletesLateTicketInsteadOfPolling() {
            var first = _search.Begin(default);
            _search.Cancel(_deleted.Add);
            Assert.That(first.IsCancellationRequested, Is.True);
            Assert.That(_search.AcceptTicket(first, "late", _deleted.Add), Is.False);
            Assert.That(_search.TicketId, Is.Null);
            Assert.That(_deleted, Is.EqualTo(new[] { "late" }));
        }

        [Test]
        public void OldResponseAndFinallyCannotReplaceOrDisposeNewAttempt() {
            var first = _search.Begin(default);
            _search.Cancel(_deleted.Add);
            var next = _search.Begin(default);
            Assert.That(_search.AcceptTicket(next, "new", _deleted.Add), Is.True);
            Assert.That(_search.AcceptTicket(first, "old", _deleted.Add), Is.False);
            _search.Finish(first);
            Assert.That(_search.TicketId, Is.EqualTo("new"));
            Assert.That(next.IsCancellationRequested, Is.False);
            _search.Cancel(_deleted.Add);
            Assert.That(next.IsCancellationRequested, Is.True);
            Assert.That(_deleted, Is.EqualTo(new[] { "old", "new" }));
        }

        [Test]
        public void DoubleCancellationDeletesActiveTicketOnce() {
            var attempt = _search.Begin(default);
            _search.AcceptTicket(attempt, "active", _deleted.Add);
            _search.Cancel(_deleted.Add);
            _search.Cancel(_deleted.Add);
            Assert.That(_deleted, Is.EqualTo(new[] { "active" }));
        }

        [Test]
        public void SessionShutdownRejectsLateTicket() {
            using var session = new CancellationTokenSource();
            var attempt = _search.Begin(session.Token);
            session.Cancel();
            Assert.That(_search.AcceptTicket(attempt, "late", _deleted.Add), Is.False);
            Assert.That(_deleted, Is.EqualTo(new[] { "late" }));
        }
    }
}
