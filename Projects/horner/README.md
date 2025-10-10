# Horner Polynomial Evaluation

This project provides a PlatformIO example that evaluates polynomials using Horner's method with single-precision floats.

## Overview

Horner is a PlatformIO example that evaluates polynomials using Horner's method with single-precision floats. The program repeatedly generates random polynomial coefficients and an evaluation point, evaluates the polynomial using Horner's method, and prints the last computed result using the board's UART/console.

## Features

- **Random Coefficient Generation**: Automatically generates polynomial coefficients and evaluation points
- **Horner's Method**: Efficient polynomial evaluation using Horner's algorithm
- **Single-Precision Floats**: All computations use 32-bit floating-point arithmetic
- **UART Output**: Results printed via board's console (example: "Last float result: 3.750025")

## Project Structure

```
.
├── platformio.ini              # PlatformIO project configuration
├── README.md                   # This file
└── src/
    └── main.c                  # Core implementation: random coefficient generation, Horner evaluation, simple PRNG
```

## Building

### Quick build (PlatformIO CLI)

From repository root:

```bash
pio run -d Projects/horner
```

### Build using Docker (reproducible)

Build image (repo root):

```bash
docker build -t fphub-pio:latest .
```

Run build inside container:

```bash
docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/horner
```

On Windows use the equivalent mount syntax (see repository README).

## Configuration

### Key parameters (edit src/main.c)

- **DEGREE**: Polynomial degree (currently 10)
- **NUM_TRIALS**: Number of random polynomials to evaluate (currently 1000)
- **MIN_COEF / MAX_COEF**: Range for polynomial coefficients
- **MIN_EVAL / MAX_EVAL**: Range for evaluation point
- **PRNG Seed**: Simple xorshift32 seeded via seed_prng(1) in main.c; change the seed to alter reproducibility

## Notes

- The example uses a deterministic PRNG seeded in main.c. For repeatable runs, set the seed to a fixed value; for varied tests, seed with a changing value (e.g., a timer or host-supplied value)
- The `-ffp-contract=off` compiler flag is used to disable floating-point contraction (e.g., fused multiply-add, FMA). This ensures that floating-point operations are not combined into a single instruction, which is useful for testing individual floating-point instructions. If you want to test the behavior with FMA enabled, feel free to remove this flag from the build configuration in platformio.ini file
