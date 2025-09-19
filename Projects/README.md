# Projects

This folder contains small, self-contained PlatformIO example projects that demonstrate using FPHUBunit with ZFINX and a custom FPU.

Included projects:
- helloworld — minimal "hello world" example printing a floating-point addition.
- horner — floating-point polynomial evaluation (Horner's method).
- neural — small neural-network-like computation exercising FP ops.

Quick build (PlatformIO CLI)
- From repository root:
  - pio run -d Projects/helloworld
  - pio run -d Projects/horner
  - pio run -d Projects/neural

Using Docker (recommended for reproducible toolchain)
- Build the image from repo root:
  - docker build -t fphub-pio:latest .
- Run a build inside the container (example):
  - docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest pio run -d Projects/helloworld

Notes
- Each project contains its own README and PlatformIO configuration. Check those for project-specific details.
- If builds fail, run Scripts/setup-mod.sh (or use the Docker image which runs it) to apply required PlatformIO/toolchain modifications.
- See the repository README for more details about the Docker image, setup script, and references.
