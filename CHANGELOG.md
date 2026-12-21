# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

* Added Stream Realtime Database Methods and Component
* Added type hints to all public methods and functions
* Added `RealtimeDatabase.get_data_with_etag`, `conditional_upload_data` and `SERVER_TIMESTAMP`, for changing shared data safely when several clients write at once.

### Changed

* Update Grasshopper components to build as CPython 3.x components
* Migrated documentation to Mkdocs format
* Fixed `RealtimeDatabase.construct_reference` returning one shared object, so a second reference changed the first one's path. Each reference is now independent and shares only the Firebase app and its session.
* `RealtimeDatabase.get_data` returns what is stored: a dict for an object, as before, and otherwise the value itself or None, where it used to fail. `upload_data` returns the stored data, with server values filled in.
* `compas_timber` is now an optional dependency, installed with `compas_xr[timber]`. Only `compas_xr.project` needs it.

### Removed

* Removed Support for IronPython 2.7 support
* Refactored RealtimeDatabase and Storage Classes to path based references.
* Removes dependency on `compas_fab`
* Removed Rhino 7 post installation hooks

## [1.0.0] 2024-06-26

### Added

### Changed

### Removed


## [0.9.5] 2024-06-24

### Added

### Changed

### Removed


## [0.9.4] 2024-06-24

### Changed

* Fixed missing dependency for GH.

## [0.9.3] 2024-06-24

### Added

* Add GH components to release.


## [0.9.2] 2024-06-24

### Added

### Changed

### Removed


## [0.9.1] 2024-06-24

* Zenodo DOI generation.

## [0.9.0] 2024-06-24

* Initial release.

