using System;
using System.IO;
using Diagnostics;
using UnityEngine;

namespace Game.Settings {
    public static class SettingsFile {
        private const string FileName = "settings.json";
        private const string BackupFileName = "settings.bak.json";

        private static string GetSettingsPath(string directory) {
            return Path.Combine(directory ?? Application.persistentDataPath, FileName);
        }

        private static string GetBackupPath(string directory) {
            return Path.Combine(directory ?? Application.persistentDataPath, BackupFileName);
        }

        public static bool TryLoad(out SettingsData data, string directory = null) {
            data = null;

            var path = GetSettingsPath(directory);
            if(!File.Exists(path)) {
                return false;
            }

            try {
                var raw = File.ReadAllText(path);
                if(string.IsNullOrWhiteSpace(raw)) {
                    return false;
                }

                var decodeResult = SecureJsonFile.TryDecode(path, raw, out var json, directory);
                if(decodeResult == SecureJsonFile.DecodeResult.InvalidOrTampered) {
                    DevLog.LogWarning("[Settings] settings.json failed integrity checks or is unreadable.");
                    return false;
                }

                var loaded = JsonUtility.FromJson<SettingsData>(json);
                if(loaded == null) {
                    return false;
                }

                data = loaded;
                if(decodeResult == SecureJsonFile.DecodeResult.LegacyPlaintext) {
                    Save(data, directory); // One-time migration from plaintext settings.
                }
                return true;
            } catch(Exception e) {
                DevLog.LogWarning($"[Settings] Failed to read/parse settings.json: {e.Message}");
                return false;
            }
        }

        public static void Save(SettingsData data, string directory = null) {
            if(data == null) return;

            var path = GetSettingsPath(directory);
            var backupPath = GetBackupPath(directory);
            var tmpPath = path + ".tmp";

            try {
                var dir = Path.GetDirectoryName(path);
                if(dir is { Length: > 0 } && !Directory.Exists(dir)) {
                    Directory.CreateDirectory(dir);
                }

                // Backup previous settings file (best effort).
                if(File.Exists(path)) {
                    File.Copy(path, backupPath, overwrite: true);
                }

                var json = JsonUtility.ToJson(data, prettyPrint: false);
                var protectedPayload = SecureJsonFile.Encode(path, json, directory);
                File.WriteAllText(tmpPath, protectedPayload);

                if(File.Exists(path)) {
                    File.Delete(path);
                }

                File.Move(tmpPath, path);
            } catch(Exception e) {
                DevLog.LogError($"[Settings] Failed to save settings.json: {e.Message}");
                // Best effort cleanup.
                try {
                    if(File.Exists(tmpPath)) File.Delete(tmpPath);
                } catch(Exception cleanupError) {
                    DevLog.LogWarning(
                        $"[Settings] Failed to cleanup temp settings file '{tmpPath}': {cleanupError.Message}");
                }
            }
        }

        public static void QuarantineCorrupt(string directory = null) {
            var path = GetSettingsPath(directory);
            if(!File.Exists(path)) return;

            try {
                var stamp = DateTime.UtcNow.ToString("yyyyMMdd_HHmmss");
                var dir = Path.GetDirectoryName(path);
                var name = $"settings.corrupt.{stamp}.json";
                var dst = dir is { Length: > 0 }
                    ? Path.Combine(dir, name)
                    : name;
                File.Move(path, dst);
            } catch(Exception e) {
                DevLog.LogWarning($"[Settings] Failed to quarantine corrupt settings file '{path}': {e.Message}");
            }
        }
    }
}

