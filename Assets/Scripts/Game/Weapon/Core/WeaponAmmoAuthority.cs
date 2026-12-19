using System;
using System.Collections.Generic;
using Game.Match;
using UnityEngine;

namespace Game.Weapon.Core {
    internal sealed class WeaponAmmoAuthority {
        // Presentation cache only. Authority always reads the replicated player state.
        private readonly Dictionary<int, int> _weaponAmmo = new();
        private readonly Func<MatchPlayerStateProxy> _resolve;

        public WeaponAmmoAuthority(Func<MatchPlayerStateProxy> resolve) {
            _resolve = resolve;
        }

        public void ClearAll() {
            _weaponAmmo.Clear();
        }

        public void CacheCurrentAmmo(int weaponIndex, int currentAmmo) {
            if(weaponIndex < 0) return;
            _weaponAmmo[weaponIndex] = Mathf.Max(0, currentAmmo);
        }

        public int ResolveRestoredAmmo(int weaponIndex, int magCapacity, bool seedWhenMissing) {
            var clampedCapacity = Mathf.Max(1, magCapacity);
            if(_weaponAmmo.TryGetValue(weaponIndex, out var storedAmmo)) {
                var clampedStored = Mathf.Clamp(storedAmmo, 0, clampedCapacity);
                _weaponAmmo[weaponIndex] = clampedStored;
                return clampedStored;
            }

            if(seedWhenMissing) {
                _weaponAmmo[weaponIndex] = clampedCapacity;
            }

            return clampedCapacity;
        }

        public void SeedMagazine(int weaponIndex, int magCapacity) {
            if(weaponIndex < 0) return;
            _weaponAmmo[weaponIndex] = Mathf.Clamp(magCapacity, 0, int.MaxValue);
        }

        public void SetLocalAmmo(int weaponIndex, int ammo) {
            if(weaponIndex < 0) return;
            _weaponAmmo[weaponIndex] = Mathf.Max(0, ammo);
        }

        public void ResetAllWeaponAmmo(IReadOnlyList<WeaponData> weaponDataList, Func<WeaponData, int> resolveWeaponCapacity) {
            _weaponAmmo.Clear();
            var player = _resolve();
            if(player != null && player.HasAuthority && player.Magazines.Count > 0) player.Magazines.Clear();
            if(weaponDataList == null) return;

            for(var i = 0; i < weaponDataList.Count; i++) {
                var data = weaponDataList[i];
                if(data == null) continue;

                var magCapacity = resolveWeaponCapacity(data);
                var clampedCapacity = Mathf.Clamp(magCapacity, 0, int.MaxValue);
                _weaponAmmo[i] = clampedCapacity;
            }
        }

        public bool RegisterServerShot(
            int weaponIndex,
            ulong shotId,
            double now,
            float clientShotTime,
            float fireRateGraceSeconds,
            Func<int, WeaponData> getWeaponDataByIndex,
            Func<WeaponData, int> resolveWeaponCapacity,
            out string reason) {
            reason = null;
            var data = getWeaponDataByIndex(weaponIndex);
            if(data == null) {
                reason = "unknown weapon";
                return false;
            }

            var player = _resolve();
            if(player == null || !player.HasAuthority) {
                reason = "weapon state unavailable";
                return false;
            }
            var state = player.ReadMagazine(weaponIndex, resolveWeaponCapacity(data));
            if(shotId == state.LastShotId) {
                reason = "duplicate shot";
                return false;
            }

            if(shotId < state.LastShotId) {
                reason = "shot id rewind";
                return false;
            }

            var minInterval = Mathf.Max(0.01f, data.fireRate - fireRateGraceSeconds);
            if(state.LastClientShotTime > 0f && clientShotTime > state.LastClientShotTime) {
                if(clientShotTime - state.LastClientShotTime < minInterval) {
                    reason = "firing too fast";
                    return false;
                }
            } else if(state.LastShotReceiveTime > 0f) {
                if(now - state.LastShotReceiveTime < minInterval) {
                    reason = "firing too fast";
                    return false;
                }
            }

            if(state.Ammo <= 0) {
                reason = "no ammo";
                return false;
            }

            state.Ammo = Mathf.Max(0, state.Ammo - 1);
            state.LastShotReceiveTime = now;
            state.LastClientShotTime = Mathf.Max(clientShotTime, state.LastClientShotTime);
            state.LastShotId = shotId;
            state.AcceptedClaimsForLastShot = 0;
            player.WriteMagazine(weaponIndex, state);
            return true;
        }

        public bool ValidateServerHitClaim(
            int weaponIndex,
            ulong shotId,
            Func<int, WeaponData> getWeaponDataByIndex,
            Func<WeaponData, int> resolveWeaponCapacity,
            out string reason) {
            reason = null;
            var data = getWeaponDataByIndex(weaponIndex);
            if(data == null) {
                reason = "unknown weapon";
                return false;
            }

            var player = _resolve();
            if(player == null || !player.HasAuthority) {
                reason = "weapon state unavailable";
                return false;
            }
            var state = player.ReadMagazine(weaponIndex, resolveWeaponCapacity(data));
            if(shotId < state.LastShotId) {
                reason = "stale hit claim";
                return false;
            }

            if(shotId > state.LastShotId) {
                reason = "unregistered shot";
                return false;
            }

            var maxClaimsForShot = data.usePelletSpread ? Mathf.Max(1, data.pelletCount) : 1;
            if(state.AcceptedClaimsForLastShot >= maxClaimsForShot) {
                reason = "too many hit claims for shot";
                return false;
            }

            state.AcceptedClaimsForLastShot++;
            player.WriteMagazine(weaponIndex, state);
            return true;
        }

        public void UpdateServerAmmo(
            int weaponIndex,
            int ammo,
            Func<int, WeaponData> getWeaponDataByIndex,
            Func<WeaponData, int> resolveWeaponCapacity) {
            var data = getWeaponDataByIndex(weaponIndex);
            if(data == null) return;

            var magCapacity = resolveWeaponCapacity(data);
            var clamped = Mathf.Clamp(ammo, 0, magCapacity);
            var player = _resolve();
            if(player == null || !player.HasAuthority) return;
            var state = player.ReadMagazine(weaponIndex, magCapacity);
            state.Ammo = clamped;
            player.WriteMagazine(weaponIndex, state);
        }

        public int GetServerAmmo(
            int weaponIndex,
            Func<int, WeaponData> getWeaponDataByIndex,
            Func<WeaponData, int> resolveWeaponCapacity) {
            var data = getWeaponDataByIndex(weaponIndex);
            if(data == null) return 0;

            var magCapacity = resolveWeaponCapacity(data);
            var player = _resolve();
            return player == null ? 0 : Mathf.Clamp(player.ReadMagazine(weaponIndex, magCapacity).Ammo, 0, magCapacity);
        }

        public bool TryIncrementServerAmmo(
            int weaponIndex,
            Func<int, WeaponData> getWeaponDataByIndex,
            Func<WeaponData, int> resolveWeaponCapacity,
            out int ammo,
            out string reason) {
            ammo = 0;
            reason = null;

            var data = getWeaponDataByIndex(weaponIndex);
            if(data == null) {
                reason = "unknown weapon";
                return false;
            }

            var magCapacity = Mathf.Max(0, resolveWeaponCapacity(data));
            var player = _resolve();
            if(player == null || !player.HasAuthority) {
                reason = "weapon state unavailable";
                return false;
            }
            var state = player.ReadMagazine(weaponIndex, magCapacity);
            if(state.Ammo >= magCapacity) {
                reason = "mag full";
                ammo = state.Ammo;
                return false;
            }

            state.Ammo = Mathf.Min(state.Ammo + 1, magCapacity);
            player.WriteMagazine(weaponIndex, state);
            ammo = state.Ammo;
            return true;
        }
    }
}
