- **Service images now verify the uv release they install (#161).** The production service
  images and Lite download the pinned `uv` 0.13.4 binary plus its architecture-specific
  checksum-verified MIT notice, so a modified release tarball or licence file fails the build
  before installation.
