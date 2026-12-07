# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 1.0.1

### Changed
- Added an en.json translation file to resolve issue where the configuration flow had no titles when a different language was selected. 

## 1.0.0

### Added
- Initial release of MtnPowder Home Assistant integration
- Support for comprehensive ski resort monitoring
- Sensors for operating status, snow reports, trail counts, lift status, and activities
- Weather entities with current conditions and 5-day forecasts
- Smart caching with ETag and Last-Modified headers
- HACS support
- Comprehensive test suite

### Changed
- Updated weather condition mapping for better HA compatibility

### Fixed
- Fixed JSON parsing issues in sample feed data