using System;
using System.IO;
using Game.Match;
using NUnit.Framework;

namespace Tests.Editor {
    public class PlaytestPartyInviteTests {
        private static readonly DateTime Now = new(2026, 12, 19, 1, 0, 0, DateTimeKind.Utc);
        private string _root;

        [SetUp]
        public void CreateProject() {
            _root = Path.Combine(Path.GetTempPath(), "HopInvite-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(Path.Combine(_root, "Library"));
        }

        [TearDown]
        public void RemoveEmptyProject() {
            Directory.Delete(Path.Combine(_root, "Library"));
            Directory.Delete(_root);
        }

        private PlaytestPartyInvite Host() => new(Path.Combine(_root, "Assets"), Now);
        private PlaytestPartyInvite Clone(string id, int start = 0) =>
            new(Path.Combine(_root, "Library", "VP", "mppm" + id, "Assets"), Now.AddSeconds(start));

        [Test]
        public void OneInviteReachesBothClonesOnceAndCanBeRepeated() {
            using var host = Host();
            using var p2 = Clone("aaa");
            using var p3 = Clone("bbb");
            Assert.That(host.IsClone, Is.False);
            Assert.That(p2.IsClone, Is.True);
            Assert.That(p2.Take(Now), Is.Null);
            host.Publish("party", Now);
            Assert.That(host.Take(Now), Is.Null);
            Assert.That(p2.Take(Now), Is.EqualTo("party"));
            Assert.That(p3.Take(Now), Is.EqualTo("party"));
            Assert.That(p2.Take(Now.AddSeconds(1)), Is.Null);
            host.Publish("party", Now.AddSeconds(2));
            Assert.That(p2.Take(Now.AddSeconds(2)), Is.EqualTo("party"));
        }

        [Test]
        public void StaleFutureAndClosedInvitesAreIgnored() {
            using var host = Host();
            using var current = Clone("current");
            using var later = Clone("later", 2);
            host.Publish("old", Now.AddSeconds(1));
            Assert.That(current.Take(Now), Is.Null);
            Assert.That(later.Take(Now.AddSeconds(3)), Is.Null);
            Assert.That(current.Take(Now.AddSeconds(31)), Is.Null);
            host.Publish("closed", Now.AddSeconds(32));
            host.Dispose();
            Assert.That(current.Take(Now.AddSeconds(33)), Is.Null);
        }

        [Test]
        public void CloneCannotInviteAndSimilarProjectNameIsNotAClone() {
            using var clone = Clone("aaa");
            using var other = new PlaytestPartyInvite(Path.Combine(_root, "mppmProject", "Assets"), Now);
            Assert.Throws<InvalidOperationException>(() => clone.Publish("no", Now));
            Assert.That(other.IsClone, Is.False);
        }
    }
}
