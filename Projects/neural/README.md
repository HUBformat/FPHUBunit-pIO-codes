# Neural Network Floating-Point Example

This project provides a small neural network floating-point example using PlatformIO for RISC-V hardware platforms.

## Overview

This is a minimal, self-contained PlatformIO project that trains a tiny neural network on basic boolean functions. It demonstrates floating-point use, simple training loop, and bit-level float construction are used to exercise FPU/ZFINX behavior.

## Project Structure

```
.
├── platformio.ini              # PlatformIO configuration
├── README.md                   # This file
└── src/
    ├── main.c                  # Program entry, training loop, platform-specific UART/print helpers, and network dump
    ├── neural.h                # Network and trainer definitions, sizes and API
    └── neural.c                # Implementation: init, predict, train, helper functions (sigmoid, negation via bit trick)
```

## Building

### Quick build (PlatformIO CLI)

Using PlatformIO CLI (local setup):

From repository root:

```bash
pio run -d Projects/neural
```

If you need to apply local modifications for the toolchain, run `Scripts/setup-mod.sh` (Linux) or use the provided Docker image described in the repository README.

### Docker Build (Recommended)

Using Docker (recommended for reproducible toolchain with ZFINX support):

Build image from repo root:

```bash
docker build -t fphub-pio:latest .
```

Run a build inside the container:

```bash
docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/neural
```

## Configuration

The `-ffp-contract=off` compiler flag is used to disable floating-point contraction (e.g., fused multiply-add, FMA). This ensures that floating-point operations are not combined into a single instruction, which is useful for testing individual floating-point instructions. If you want to test the behavior with FMA enabled, feel free to remove this flag from the build configuration in platformio.ini file.

## Notes

- The example prints via board-specific helpers; ensure the correct platform macro is defined by the build configuration
- The code deliberately uses a bit-constructed negative half and inline fadd.s in places to encourage use of floating-point instructions (useful when testing ZFINX/custom FPU behavior)
- All buffers are statically allocated to avoid dynamic allocation on bare-metal

## License

MIT (see header comments in source files for full text).

## Attribution

Based on "Neural Network in All Languages" by Daniel Lidström — https://github.com/dlidstrom/NeuralNetworkInAllLangs (MIT). This repository adapts that example for a C/PlatformIO environment using float and targeting our HW changes. 