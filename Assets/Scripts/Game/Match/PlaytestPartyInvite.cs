#if UNITY_EDITOR
using System;
using System.IO;

namespace Game.Match {
    // MPPM editors run as separate processes under <project>/Library/VP/mppm*/.
    // Only the main Editor publishes. Nothing goes into Assets, preferences or source control.
    public sealed class PlaytestPartyInvite : IDisposable {
        private const string FileName = "HOP-PlaytestParty.tmp";
        private readonly string _path;
        private readonly DateTime _started;
        private DateTime _lastRead;
        private FileStream _publisher;
        public bool IsClone { get; }
        public bool Publishing => _publisher != null;

        public PlaytestPartyInvite(string dataPath, DateTime started) {
            var project = Directory.GetParent(dataPath);
            var vp = project?.Parent;
            IsClone = project != null && project.Name.StartsWith("mppm", StringComparison.OrdinalIgnoreCase)
                && vp?.Name == "VP" && vp.Parent?.Name == "Library";
            var library = IsClone ? vp.Parent.FullName : Path.Combine(project.FullName, "Library");
            _path = Path.Combine(library, FileName);
            _started = started;
        }

        public void Publish(string code, DateTime now) {
            if(IsClone || string.IsNullOrWhiteSpace(code)) throw new InvalidOperationException();
            Dispose();
            try {
                _publisher = new FileStream(_path, FileMode.Create, FileAccess.Write,
                    FileShare.Read | FileShare.Delete, 4096, FileOptions.DeleteOnClose);
                using var writer = new BinaryWriter(_publisher, System.Text.Encoding.UTF8, true);
                writer.Write(now.Ticks);
                writer.Write(code);
                writer.Flush();
            } catch {
                Dispose();
                throw;
            }
        }

        public string Take(DateTime now) {
            if(!IsClone || !File.Exists(_path)) return null;
            try {
                using var file = new FileStream(_path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
                using var reader = new BinaryReader(file);
                var sent = new DateTime(reader.ReadInt64(), DateTimeKind.Utc);
                if(sent <= _lastRead || sent < _started || sent > now || (now - sent).TotalSeconds >= 30) return null;
                var code = reader.ReadString();
                _lastRead = sent;
                return code;
            } catch(IOException) {
                // The host can still be writing or closing the invitation. Retry on the next poll.
                return null;
            }
        }

        public void Dispose() {
            _publisher?.Dispose();
            _publisher = null;
        }
    }
}
#endif
