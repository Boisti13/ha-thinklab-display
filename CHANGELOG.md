# Changelog

All notable changes, newest first. Each release is tagged `vX.Y.Z` on `main`.

## v0.3.1 — 2026-12-26

### Under the hood

- Tests pin `habluetooth<10`: 10.0 renamed `util.recover_adapter`, which
  pytest-homeassistant-custom-component's Bluetooth fixture still patches
  (the weekly check on 2026-12-21 failed on it).

## v0.3.0 — 2026-12-14

### Added
- **Disk sensors**: one binary sensor per disk of the host (*Disk sda*, …; device class *running*): on while it spins, off while it sleeps (the host reads it without waking the disk; NVMe always counts as on). Disks that appear later are added; unavailable while the host link is stale. Needs board firmware 0.3.6.

## v0.2.1 — 2026-12-14

### Fixed
- After switching the fan back to auto (or setting a duty), the duty slider and sensor kept the old value until the next poll (30 s by default): the board ramps to the new duty at 10 %/s, so the read right after the command still saw the old one. The integration now reads the status again 12 s after a fan command.

## v0.2.0 — 2026-11-15

### Added
- **Fan 2 speed** sensor (both fans share the board's PWM line), **Fan stalled** problem sensor, and the diagnostics **Fan minimum duty** and **Fan stall kicks** (off by default). They need firmware 0.3.4; with older firmware they stay unknown.

### Changed
- The fan speed sensor is now named *Fan 1 speed*; a new install creates it as `sensor.<board>_fan_1_speed`, existing ones keep their entity ID.

## v0.1.0 — 2026-11-15

### Added
- First version: config flow with mDNS discovery (`_arduino._tcp`; with firmware 0.3.3+ the announced MAC recognises a board that is set up already), re-auth, reconfigure and a poll-interval option; one device per board (ID from its MAC).
- Sensors: case temperature, fan duty, speed, curve demand and manual time left, host answer age, Wi-Fi signal, last restart, parse errors.
- Binary sensors: host link problem, fan running.
- Fan mode select (auto / manual), fan duty number (sets manual), buttons for next page, redraw and restart.
- Diagnostics (login and SSID redacted); English and German; brand icon.

### Under the hood
- Tests with `pytest-homeassistant-custom-component`; GitHub checks: hassfest, HACS, ruff, tests on the newest and on Home Assistant 2025.8.
