# Changelog

## 1.1.0 (not released yet)

First tagged release. Entity IDs are the same as in 1.0.0.

### Fixed

- The clock's password could end up in the Home Assistant log when a reply was not valid JSON.
- A single tube went back to "on" right after being turned off.
- The lowest brightness turned the clock off.
- The second of two quick commands took up to 10 seconds to show up.
- The address of another device could be accepted as a clock.
- A command to an unreachable clock gave "unknown error" instead of the reason.

### Added

- Reconfigure: change the address of the clock and keep its entities.
- Icon, license, automated tests and checks.

### Changed

- Home Assistant 2025.1.4 is now the minimum version.

## 1.0.0 (2026-04-04)

First public version, never tagged: lights for all tubes and for each tube, effect selector.
