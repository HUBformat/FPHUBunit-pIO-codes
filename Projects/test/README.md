# RISC-V Floating-Point Unit Test Suite

This project provides an automated testing framework for RISC-V floating-point operations using PlatformIO and the SweRVolf FPGA platform.

## Overview

This test suite validates hardware floating-point operations against reference test vectors from the FPHUB dataset. 
It automatically generates test cases from CSV files generated with [HUBSim](https://github.com/HUBformat/HUBsim) and executes them on RISC-V hardware to verify correct implementation of IEEE 754 floating-point arithmetic.

## Features

- **Automated Test Generation**: Python script (`codegen.py`) automatically generates C test code from CSV test vectors
- **Hardware Testing**: Tests execute directly on RISC-V hardware using inline assembly for FP operations
- **Multiple Operations Supported**: Tests operations depending on the filename of the CSV
- **Mismatch Tracking**: Automatically counts mismatches between expected and actual results

## Project Structure

```
.
├── platformio.ini              # PlatformIO configuration
├── codegen.py                  # Test generation script
├── README.md                   # This file
└── src/
    ├── main.c                  # Main test harness
    └── files/                  # CSV test vectors
        ├── hub_float_addition_exp8_mant23_sampled.csv
        ├── hub_float_division_exp8_mant23_sampled.csv
        ├── hub_float_multiplication_exp8_mant23_sampled.csv
        └── hub_float_sqrt_exp8_mant23_sampled.csv
```

## Building

### Quick build (PlatformIO CLI)

The build process automatically generates tests from CSV files before compilation. So just run from repository root:

```bash
pio run -d Projects/test
```

The `codegen.py` script will:
1. Backup the original `main.c`
2. Parse all CSV files in `src/files/`
3. Generate up to 500 test calls per operation
4. Insert test calls into `main.c`
5. Restore original `main.c` after build

### Configuration

## Test Vector Format

CSV files should contain the following columns (as in HUBSim output):

- **For 2-operand operations** (add, mul, div):
  - `X`: First operand (hex format, 32-bit)
  - `Y`: Second operand (hex format, 32-bit)
  - `Z`: Expected result (hex format, 32-bit)

- **For 1-operand operations** (sqrt):
  - `X`: Input operand (hex format, 32-bit)
  - `Z`: Expected result (hex format, 32-bit)

## How It Works

1. **Pre-build**: `codegen.py` runs as a PlatformIO pre-build script
2. **Test Generation**: CSV files are parsed and converted to C function calls
3. **Code Injection**: Test calls are inserted into `main.c` between the first comment and `return 0;`
4. **Compilation**: Standard PlatformIO build process
5. **Cleanup**: Original `main.c` is restored after build

## Testing Functions

- `test_fp_op2_s_hex()`: Tests 2-operand floating-point operations
- `test_fp_op3_s_hex()`: Tests 3-operand fused multiply-add operations

Both functions:
- Convert hex values to floats
- Execute the operation using inline assembly or standard C
- Compare results bit-by-bit with expected values
- Track mismatches in global counter