using System;
using System.Collections.Generic;
using Events;
using UnityEngine;

namespace Game.Settings {
    public static class GameSettings {
        private static SettingsData data;
        private static bool loaded;

        public static SettingsData Data {
            get {
                EnsureLoaded();
                return data;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        private static void Preload() {
            EnsureLoaded();
        }

        private static void EnsureLoaded() {
            if(loaded) return;
            loaded = true;

            if(SettingsFile.TryLoad(out var settingsData) && settingsData != null) {
                data = settingsData;
                ValidateAndClamp(data);
                ApplyEventBusDiagnostics(data);
                return;
            }

            // If load failed, quarantine any existing file and regenerate.
            SettingsFile.QuarantineCorrupt();

            data = new SettingsData();
            new LegacySettingsMigration().Apply(data);
            ValidateAndClamp(data);
            ApplyEventBusDiagnostics(data);
            SettingsFile.Save(data);
        }

        public static void Save() {
            EnsureLoaded();
            ValidateAndClamp(data);
            ApplyEventBusDiagnostics(data);
            SettingsFile.Save(data);
            EventBus.Publish(new GameSettingsChangedEvent());
        }

        private static void ValidateAndClamp(SettingsData d) {
            if(d == null) return;

            var loadedVersion = d.version;

            if(d.audio == null) d.audio = new SettingsData.AudioSettings();
            if(d.controls == null) d.controls = new SettingsData.ControlsSettings();
            if(d.video == null) d.video = new SettingsData.VideoSettings();
            if(d.social == null) d.social = new SettingsData.SocialSettings();
            if(d.player == null) d.player = new SettingsData.PlayerSettings();
            if(d.player.customization == null) d.player.customization = new SettingsData.CustomizationSettings();
            if(d.keybinds == null) d.keybinds = new SettingsData.KeybindSettings();
            if(d.keybinds.entries == null) d.keybinds.entries = new List<SettingsData.KeybindEntry>();
            SanitizeKeybindEntries(d.keybinds.entries);

            // Audio (dB). Keep within sane mixer ranges.
            d.audio.masterVolumeDb = Mathf.Clamp(d.audio.masterVolumeDb, -80f, 20f);
            d.audio.musicVolumeDb = Mathf.Clamp(d.audio.musicVolumeDb, -80f, 20f);
            d.audio.sfxVolumeDb = Mathf.Clamp(d.audio.sfxVolumeDb, -80f, 20f);

            // Controls
            d.controls.sensitivity = Mathf.Clamp(d.controls.sensitivity, 0.01f, 5f);
            d.controls.grappleIndicator = Mathf.Clamp(d.controls.grappleIndicator, 0, 2);
            d.controls.crosshairStyle = Mathf.Clamp(d.controls.crosshairStyle, 0, 1);
            d.controls.crosshairColor = Mathf.Clamp(d.controls.crosshairColor, 0, 3);
            if(string.IsNullOrWhiteSpace(d.video.mainMenuBackgroundSelection)) {
                d.video.mainMenuBackgroundSelection = "Random";
            }

            // Social
            d.social.voiceInputMode = Mathf.Clamp(d.social.voiceInputMode, 0, 1);
            d.social.voiceVolume = Mathf.Clamp01(d.social.voiceVolume);
            d.social.voiceInputVolume = Mathf.Clamp01(d.social.voiceInputVolume);
            if(string.IsNullOrWhiteSpace(d.social.voiceInputDevice)) {
                d.social.voiceInputDevice = "Default";
            }

            if(d.social.mutedPlayers == null) d.social.mutedPlayers = new List<string>();
            if(d.social.blockedPlayers == null) d.social.blockedPlayers = new List<string>();
            TrimList(d.social.mutedPlayers, 200);
            TrimList(d.social.blockedPlayers, 200);
            if(loadedVersion < 4) {
                d.social.EventBusDiagnosticsEnabled = true;
            }

            // Player
            d.player.primaryWeaponIndex = Mathf.Max(0, d.player.primaryWeaponIndex);
            d.player.secondaryWeaponIndex = Mathf.Max(0, d.player.secondaryWeaponIndex);
            d.player.tertiaryWeaponIndex = Mathf.Max(0, d.player.tertiaryWeaponIndex);

            // Customization
            d.player.customization.materialPacketIndex = Mathf.Max(0, d.player.customization.materialPacketIndex);
            d.player.customization.smoothness = Mathf.Clamp01(d.player.customization.smoothness);
            d.player.customization.metallic = Mathf.Clamp01(d.player.customization.metallic);
            d.player.customization.heightStrength = Mathf.Clamp(d.player.customization.heightStrength, 0.005f, 0.08f);

            if(d.version < SettingsData.CurrentVersion) {
                d.version = SettingsData.CurrentVersion;
            }
        }

        private static void ApplyEventBusDiagnostics(SettingsData d) {
            var diagnosticsEnabled = d?.social == null || d.social.EventBusDiagnosticsEnabled;
            EventBus.SetFailureCaptureEnabled(diagnosticsEnabled);
            EventBus.SetFailureFileLogging(diagnosticsEnabled);
        }

        private static void TrimList(List<string> list, int max) {
            if(list == null) return;
            while(list.Count > max) {
                list.RemoveAt(0);
            }
        }

        private static void SanitizeKeybindEntries(List<SettingsData.KeybindEntry> entries) {
            if(entries == null) return;

            var seen = new HashSet<string>();
            for(var i = entries.Count - 1; i >= 0; i--) {
                var e = entries[i];
                if(e == null) {
                    entries.RemoveAt(i);
                    continue;
                }

                if(string.IsNullOrWhiteSpace(e.name)) {
                    entries.RemoveAt(i);
                    continue;
                }

                if(!seen.Add(e.name)) {
                    entries.RemoveAt(i);
                    continue;
                }

                if(e.binding0 == null) e.binding0 = "";
                if(e.binding1 == null) e.binding1 = "";
            }
        }

    }

    // A supplied snapshot is authoritative. Missing keys must never fall back to live preferences.
    public sealed class LegacySettingsMigration {
        private readonly IReadOnlyDictionary<string, object> snapshot;

        public LegacySettingsMigration(IReadOnlyDictionary<string, object> snapshot = null) {
            this.snapshot = snapshot;
        }

        private bool HasKey(string key) => snapshot?.ContainsKey(key) ?? PlayerPrefs.HasKey(key);
        private float GetFloat(string key, float fallback) => snapshot == null
            ? PlayerPrefs.GetFloat(key, fallback)
            : snapshot.TryGetValue(key, out var value) && value is float f ? f : fallback;
        private int GetInt(string key, int fallback) => snapshot == null
            ? PlayerPrefs.GetInt(key, fallback)
            : snapshot.TryGetValue(key, out var value) && value is int i ? i : fallback;
        private string GetString(string key, string fallback) => snapshot == null
            ? PlayerPrefs.GetString(key, fallback)
            : snapshot.TryGetValue(key, out var value) && value is string text ? text : fallback;

        public void Apply(SettingsData d) {
            if(d == null) return;

            MigrateAudioFromPlayerPrefs(d);
            MigrateControls(d);
            MigrateVideoFromPlayerPrefs(d);
            MigratePlayerLoadoutFromPlayerPrefs(d);
            MigrateCustomizationFromPlayerPrefs(d);
            MigrateSocialFromPlayerPrefs(d);
            MigrateKeybinds(d);
        }

        private void MigrateAudioFromPlayerPrefs(SettingsData d) {
            if(HasKey("MasterVolume")) d.audio.masterVolumeDb = GetFloat("MasterVolume", d.audio.masterVolumeDb);
            if(HasKey("MusicVolume")) d.audio.musicVolumeDb = GetFloat("MusicVolume", d.audio.musicVolumeDb);
            if(HasKey("SFXVolume")) d.audio.sfxVolumeDb = GetFloat("SFXVolume", d.audio.sfxVolumeDb);
        }

        private void MigrateControls(SettingsData d) {
            if(HasKey("Sensitivity")) {
                d.controls.sensitivity = GetFloat("Sensitivity", d.controls.sensitivity);
            } else if(HasKey("SensitivityX")) {
                d.controls.sensitivity = GetFloat("SensitivityX", d.controls.sensitivity);
            }

            if(HasKey("InvertY")) d.controls.invertY = GetInt("InvertY", d.controls.invertY ? 1 : 0) == 1;
            if(HasKey("PlayerTrails")) d.controls.playerTrails = GetInt("PlayerTrails", d.controls.playerTrails ? 1 : 0) == 1;
            if(HasKey("HoldMantle")) d.controls.holdMantle = GetInt("HoldMantle", d.controls.holdMantle ? 1 : 0) == 1;
            if(HasKey("AutoWallRun")) d.controls.autoWallRun = GetInt("AutoWallRun", d.controls.autoWallRun ? 1 : 0) == 1;
            if(HasKey("GrappleIndicator")) d.controls.grappleIndicator = GetInt("GrappleIndicator", d.controls.grappleIndicator);
            if(HasKey("CrosshairStyle")) d.controls.crosshairStyle = GetInt("CrosshairStyle", d.controls.crosshairStyle);
            if(HasKey("CrosshairColor")) d.controls.crosshairColor = GetInt("CrosshairColor", d.controls.crosshairColor);
        }

        private void MigrateVideoFromPlayerPrefs(SettingsData d) {
            if(HasKey("WindowMode")) d.video.windowMode = GetInt("WindowMode", d.video.windowMode);
            if(HasKey("AspectRatio")) d.video.aspectRatio = GetString("AspectRatio", d.video.aspectRatio);
            if(HasKey("ResolutionWidth")) d.video.resolutionWidth = GetInt("ResolutionWidth", d.video.resolutionWidth);
            if(HasKey("ResolutionHeight")) d.video.resolutionHeight = GetInt("ResolutionHeight", d.video.resolutionHeight);
            if(HasKey("MSAA")) d.video.msaa = GetInt("MSAA", d.video.msaa);
            if(HasKey("ShadowDistance")) d.video.shadowDistance = GetFloat("ShadowDistance", d.video.shadowDistance);
            if(HasKey("ShadowResolution")) d.video.shadowResolution = GetInt("ShadowResolution", d.video.shadowResolution);
            if(HasKey("Bloom")) d.video.bloomEnabled = GetInt("Bloom", d.video.bloomEnabled ? 1 : 0) == 1;
            if(HasKey("MotionBlur")) d.video.motionBlurEnabled = GetInt("MotionBlur", d.video.motionBlurEnabled ? 1 : 0) == 1;
            if(HasKey("FilmGrain")) d.video.filmGrainEnabled = GetInt("FilmGrain", d.video.filmGrainEnabled ? 1 : 0) == 1;
            if(HasKey("Vignette")) d.video.vignetteEnabled = GetInt("Vignette", d.video.vignetteEnabled ? 1 : 0) == 1;
            if(HasKey("VSync")) d.video.vsync = GetInt("VSync", d.video.vsync ? 1 : 0) == 1;
            if(HasKey("TargetFPS")) d.video.targetFpsIndex = GetInt("TargetFPS", d.video.targetFpsIndex);
        }

        private void MigratePlayerLoadoutFromPlayerPrefs(SettingsData d) {
            if(HasKey("PrimaryWeaponIndex")) d.player.primaryWeaponIndex = GetInt("PrimaryWeaponIndex", d.player.primaryWeaponIndex);
            if(HasKey("SecondaryWeaponIndex")) d.player.secondaryWeaponIndex = GetInt("SecondaryWeaponIndex", d.player.secondaryWeaponIndex);
            if(HasKey("TertiaryWeaponIndex")) d.player.tertiaryWeaponIndex = GetInt("TertiaryWeaponIndex", d.player.tertiaryWeaponIndex);
        }

        private void MigrateCustomizationFromPlayerPrefs(SettingsData d) {
            if(HasKey("PlayerMaterialPacketIndex")) d.player.customization.materialPacketIndex = GetInt("PlayerMaterialPacketIndex", d.player.customization.materialPacketIndex);

            TryReadVector4FromPlayerPrefs(
                "PlayerBaseColor",
                d.player.customization.baseColor,
                out d.player.customization.baseColor);

            if(HasKey("PlayerSmoothness")) d.player.customization.smoothness = GetFloat("PlayerSmoothness", d.player.customization.smoothness);
            if(HasKey("PlayerMetallic")) d.player.customization.metallic = GetFloat("PlayerMetallic", d.player.customization.metallic);

            TryReadVector4FromPlayerPrefs(
                "PlayerSpecularColor",
                d.player.customization.specularColor,
                out d.player.customization.specularColor);

            if(HasKey("PlayerHeightStrength")) d.player.customization.heightStrength = GetFloat("PlayerHeightStrength", d.player.customization.heightStrength);
            if(HasKey("PlayerEmissionEnabled")) d.player.customization.emissionEnabled = GetInt("PlayerEmissionEnabled", 0) == 1;

            TryReadVector4FromPlayerPrefs(
                "PlayerEmissionColor",
                d.player.customization.emissionColor,
                out d.player.customization.emissionColor);
        }

        private void MigrateSocialFromPlayerPrefs(SettingsData d) {
            if(HasKey("Social_VoiceInputMode")) d.social.voiceInputMode = GetInt("Social_VoiceInputMode", d.social.voiceInputMode);
            if(HasKey("Social_VoiceVolume")) d.social.voiceVolume = GetFloat("Social_VoiceVolume", d.social.voiceVolume);
            if(HasKey("Social_VoiceInputVolume")) d.social.voiceInputVolume = GetFloat("Social_VoiceInputVolume", d.social.voiceInputVolume);
            if(HasKey("Social_VoiceInputDevice")) d.social.voiceInputDevice = GetString("Social_VoiceInputDevice", d.social.voiceInputDevice);
            if(HasKey("Social_ProfanityFilter")) d.social.profanityFilterEnabled = GetInt("Social_ProfanityFilter", 0) == 1;

            MigrateLegacyCsvList("Social_MutedPlayers", d.social.mutedPlayers);
            MigrateLegacyCsvList("Social_BlockedPlayers", d.social.blockedPlayers);
        }

        private void MigrateKeybinds(SettingsData d) {
            if(d.keybinds.entries == null) d.keybinds.entries = new List<SettingsData.KeybindEntry>();

            var keybindNames = new[] {
                "forward", "back", "left", "right",
                "jump", "interact", "shoot", "ads",
                "reload", "grapple", "primary", "secondary",
                "nextweapon", "previousweapon", "ptt"
            };

            foreach(var name in keybindNames) {
                var key0 = $"Keybind_{name}_0";
                var key1 = $"Keybind_{name}_1";

                if(!HasKey(key0) && !HasKey(key1)) continue;

                var e = new SettingsData.KeybindEntry {
                    name = name,
                    binding0 = GetString(key0, ""),
                    binding1 = GetString(key1, "")
                };
                d.keybinds.entries.Add(e);
            }
        }

        private void TryReadVector4FromPlayerPrefs(string keyPrefix, Vector4 fallback, out Vector4 value) {
            var hasAnyComponent = HasKey($"{keyPrefix}R") ||
                                  HasKey($"{keyPrefix}G") ||
                                  HasKey($"{keyPrefix}B") ||
                                  HasKey($"{keyPrefix}A");

            if(!hasAnyComponent) {
                value = fallback;
                return;
            }

            var r = GetFloat($"{keyPrefix}R", fallback.x);
            var g = GetFloat($"{keyPrefix}G", fallback.y);
            var b = GetFloat($"{keyPrefix}B", fallback.z);
            var a = GetFloat($"{keyPrefix}A", fallback.w);
            value = new Vector4(r, g, b, a);
        }

        private void MigrateLegacyCsvList(string key, List<string> target) {
            if(target == null || !HasKey(key)) return;

            var csv = GetString(key, "");
            if(string.IsNullOrWhiteSpace(csv)) return;

            var parts = csv.Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
            foreach(var token in parts) {
                var id = token.Trim();
                if(string.IsNullOrWhiteSpace(id)) continue;
                target.Add(id);
            }
        }
    }
}

