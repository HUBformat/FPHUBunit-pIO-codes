# neural — small neural-network floating-point example

Overview
- Minimal, self-contained PlatformIO project that trains a tiny neural network (2 inputs, 2 hidden, 6 outputs) on basic boolean functions (XOR, XNOR, OR, AND, NOR, NAND).
- Demonstrates floating-point use, simple training loop, and bit-level float construction are used to exercise FPU/ZFINX behavior.

Files
- src/main.c — program entry, training loop, platform-specific UART/print helpers, and network dump.
- src/neural.h — network and trainer definitions, sizes and API.
- src/neural.c — implementation: init, predict, train, helper functions (sigmoid, negation via bit trick).

Build and run
- Using PlatformIO CLI (local setup):
  - From repository root:
    - pio run -d Projects/neural
  - If you need to apply local modifications for the toolchain, run Scripts/setup-mod.sh (Linux) or use the provided Docker image described in the repository README.

- Using Docker (recommended for reproducible toolchain with ZFINX support):
  - Build image from repo root:
    - docker build -t fphub-pio:latest .
  - Run a build inside the container:
    - docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/neural

Notes
- The example prints via board-specific helpers; ensure the correct platform macro is defined by the build configuration.
- The code deliberately uses a bit-constructed negative half and inline fadd.s in places to encourage use of floating-point instructions (useful when testing ZFINX/custom FPU behavior).
- All buffers are statically allocated to avoid dynamic allocation on bare-metal.
- The `-ffp-contract=off` compiler flag is used to disable floating-point contraction (e.g., fused multiply-add, FMA). This ensures that floating-point operations are not combined into a single instruction, which is useful for testing individual floating-point instructions. If you want to test the behavior with FMA enabled, feel free to remove this flag from the build configuration in platformio.ini file.

License
- MIT (see header comments in source files for full text).

Attribution
- Based on "Neural Network in All Languages" by Daniel Lidström — https://github.com/dlidstrom/NeuralNetworkInAllLangs (MIT). This repository adapts that example for a C/PlatformIO environment using float and targeting our HW changes. 