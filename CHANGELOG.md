# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 1.0.1

### Added
- A configuration options flow to add or remove monitored mountains, while restricting the integration to one config entry
- Automatic area assignment for mountain-area sensors, trails, lifts, activities, and weather entities
- Custom icons showing lift type and open/closed status, and trail difficulty and open/closed status

### Changed
- Metric sensor values use Home Assistant native values and unit conversion
- Entity names omit mountain and area prefixes; camel-case area names are spaced for readability
- HTML is removed from entity values, and "--" is treated as unavailable
- Added an en.json translation file to resolve issue where the configuration flow had no titles when a different language was selected

### Fixed
- Activity icons are selected by activity type
- Empty generated areas are removed when a mountain is deselected or the integration entry is removed; areas with remaining entities or devices are preserved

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