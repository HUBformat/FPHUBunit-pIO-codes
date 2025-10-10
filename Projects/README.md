# FPHUBunit PlatformIO Example Projects

This folder contains small, self-contained PlatformIO example projects that demonstrate using FPHUBunit with ZFINX and a custom FPU.

## Overview

These example projects showcase different aspects of floating-point operations on RISC-V hardware using the FPHUBunit framework. Each project is designed to be self-contained and demonstrates specific use cases for floating-point computation.

## Projects

### Included Projects

- **helloworld** — minimal "hello world" example printing a floating-point addition
- **horner** — floating-point polynomial evaluation (Horner's method)
- **neural** — small neural-network-like computation exercising FP ops
- **test** — automated testing framework for RISC-V floating-point operations with test vector validation

## Building

### Quick build (PlatformIO CLI)

From repository root:

```bash
pio run -d Projects/helloworld
pio run -d Projects/horner
pio run -d Projects/neural
pio run -d Projects/test
```

### Using Docker (recommended for reproducibility)

Build the Docker image:

```bash
docker build -t fphub-pio:latest .
```

Run a build inside the container (example):

```bash
docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/helloworld
```

## Configuration

### Notes

- Each project contains its own README and PlatformIO configuration. Check those for project-specific details.
- If builds fail, run `Scripts/setup-mod.sh` (or use the Docker image which runs it) to apply required PlatformIO/toolchain modifications.
- See the repository README in the root directory for more details about the Docker image, setup script, and references.
