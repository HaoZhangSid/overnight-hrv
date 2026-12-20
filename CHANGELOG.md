# Changelog

All notable changes to the Java library are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html). The public API is the exported package
`io.github.overnighthrv`.

## [Unreleased]

### Added

- Artifact detection: range check plus comparison with the local median of neighbouring beats.
- Overnight RMSSD from consecutive normal beats, with a status when there is not enough good data.
- Personal baseline: a rolling 28-night normal range on ln(RMSSD) and a status for each night.
