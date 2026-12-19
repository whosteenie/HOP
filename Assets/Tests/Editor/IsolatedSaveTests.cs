using System;
using System.IO;
using NUnit.Framework;

namespace Tests.Editor {
    public abstract class IsolatedSaveTests {
        protected string SaveDirectory { get; private set; }

        [SetUp]
        public void CreateSaveDirectory() {
            var path = Path.Combine(Path.GetTempPath(), "HOP-tests-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(path);
            SaveDirectory = path;
        }

        [TearDown]
        public void RemoveSaveDirectory() {
            if(SaveDirectory == null) return;
            foreach(var file in Directory.GetFiles(SaveDirectory)) File.Delete(file);
            Directory.Delete(SaveDirectory);
            SaveDirectory = null;
        }
    }
}
