# helloworld

Minimal PlatformIO example that demonstrates a floating-point addition using FPHUBunit + ZFINX + the custom HUB FPU.

## Project Structure

```
.
├── platformio.ini              # Project configuration for the target board/toolchain
├── README.md                   # This file
└── src/
    └── main.c                  # Main program prints a floating-point computation result
```

## Building

### Quick build (PlatformIO CLI)

From repository root:

```bash
pio run -d Projects/helloworld
```

### Build using Docker (reproducible)

Build image (from repo root):

```bash
docker build -t fphub-pio:latest .
```

Run build inside container:

```bash
docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest pio run -d Projects/helloworld
```

## Run / Inspect output

If the project is built for a board that outputs to a serial console, use PlatformIO's monitor:

```bash
pio device monitor -d Projects/helloworld -b 115200
```

For other targets, check the build log (pio run) for simulated output or test harness messages.

## Expected output

The program prints a short message with a floating-point result (e.g. a simple addition).

## Troubleshooting

- If the build fails, run `Scripts/setup-mod.sh` (or build with the Docker image which runs it) to apply required PlatformIO/toolchain modifications.
- Ensure PlatformIO and required platforms/toolchains are installed and that the toolchain supports ZFINX and the custom FPU.

## References

- RVFPGA Getting Started Guide examples