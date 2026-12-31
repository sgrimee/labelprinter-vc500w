# Changelog

Notable changes to this project, in the style of
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Add new entries under *Unreleased*.
Changes made before this file was started are in the git history.

## [Unreleased]

### Added

- CUPS backend `vc500w`: print from any application through a normal CUPS queue, with vivid mode and
  cut modes. Install it separately, see [contrib/cups](contrib/cups/README.md).
  ([#5](https://github.com/sgrimee/labelprinter-vc500w/pull/5), @joshii-h)
- gLabels templates for all cassette widths, see [contrib/glabels](contrib/glabels/README.md).
  ([#4](https://github.com/sgrimee/labelprinter-vc500w/pull/4), @joshii-h)
- `label-raw --timeout` sets how long to wait for the printer to answer a print job.
  ([#2](https://github.com/sgrimee/labelprinter-vc500w/pull/2), @joshii-h)

### Changed

- `label-raw` waits up to `print_timeout` from `config.json` (120 s if unset) instead of 30 s.
  ([#2](https://github.com/sgrimee/labelprinter-vc500w/pull/2), @joshii-h)
- `label-raw --host` defaults to `host` from `config.json`, then `192.168.0.1`.
  ([#2](https://github.com/sgrimee/labelprinter-vc500w/pull/2), @joshii-h)

### Fixed

- The queue worker no longer reprints a label when its print command times out. Its limit now follows
  `print_timeout`, and a timed-out job stays in the queue as failed.
  ([#6](https://github.com/sgrimee/labelprinter-vc500w/issues/6))
- Printing no longer blocks until the timeout after a label has already printed.
  ([#1](https://github.com/sgrimee/labelprinter-vc500w/pull/1), @joshii-h)
- 50 mm tape, which the printer reports as 51 mm, now uses the 50 mm font preset.
  ([#3](https://github.com/sgrimee/labelprinter-vc500w/pull/3), @joshii-h)
- `label-raw` no longer leaves a temporary `.jpg` behind when converting other image formats.
  ([#2](https://github.com/sgrimee/labelprinter-vc500w/pull/2), @joshii-h)
- The `vc500w` CUPS backend no longer multiplies copies when it receives the job on stdin.
  ([#8](https://github.com/sgrimee/labelprinter-vc500w/issues/8))
