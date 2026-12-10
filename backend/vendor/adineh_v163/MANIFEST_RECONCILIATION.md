# v1.6.3 overlay manifest rebuild

- Canonical archive SHA-256: `e76bbbff74d1514145f8260b1b83b50d1df1c005e7128961c0bded4bc2aa0743`
- The canonical archive root and core manifests passed before overlays were applied.
- Overlay manifest entries were independently verified before copying; merged manifests were regenerated after overlay application.
- Version-controlled overlay files independently verified: 30
- Overlay manifest files were not copied over canonical manifests.
- Root and core manifests were regenerated from the merged, verified package tree.
- Original ZIP bytes and source files were not modified.
