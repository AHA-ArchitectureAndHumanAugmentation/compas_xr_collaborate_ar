# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

* Added Stream Realtime Database Methods and Component
* Added type hints to all public methods and functions
* Added `RealtimeDatabase.get_data_with_etag`, `conditional_upload_data` and `SERVER_TIMESTAMP`, for changing shared data safely when several clients write at once.
* Added `Storage.list_files`: the files in a folder of the Storage, without an admin key.

### Changed

* Update Grasshopper components to build as CPython 3.x components
* Migrated documentation to Mkdocs format
* Fixed `RealtimeDatabase.construct_reference` returning one shared object, so a second reference changed the first one's path. Each reference is now independent and shares only the Firebase app and its session.
* Fixed the same in `Storage.construct_reference`: each Storage reference is now independent, so files can be read from several threads at once.
* `RealtimeDatabase.get_data` returns what is stored: a dict for an object, as before, and otherwise the value itself or None, where it used to fail. `upload_data` returns the stored data, with server values filled in.
* `compas_timber` is now an optional dependency, installed with `compas_xr[timber]`. Only `compas_xr.project` needs it.
* `compas_xr.project` works with `compas_timber` 3 and takes a COMPAS `Model` or `TimberModel` instead of an `Assembly` or `TimberAssembly`. Elements and joints are stored by GUID, so the current COMPAS XR Unity app can't read projects uploaded with this version.
* Changed `AssemblyExtensions` to `ModelExtensions`, with one `export_model_objs` for all models.
* Changed the two `BuildingPlanExtensions` functions to one `create_buildingplan_from_model`.
* Changed `ProjectManager.get_assembly_from_storage` to `get_model_from_storage`. `visualize_project_state` covers all models and returns the elements.
* `ProjectManager.upload_compas_object_to_storage` no longer writes pretty JSON by default, because that sorts the elements of a model by GUID.
* Fixed streams reading a big message very slowly: pyrebase searched the whole message for its end after every character. Opening a stream on a 53 KB project now takes 0.3 s instead of 8 s.

### Removed

* Removed Support for IronPython 2.7 support
* Refactored RealtimeDatabase and Storage Classes to path based references.
* Removes dependency on `compas_fab`
* Removed Rhino 7 post installation hooks
* Removed `ProjectManager.visualize_project_state_timbers`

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

