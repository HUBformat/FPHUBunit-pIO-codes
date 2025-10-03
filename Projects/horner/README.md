# horner

Horner is a PlatformIO example that evaluates polynomials using Horner's method with single-precision floats.

What the program does
- Repeatedly generates random polynomial coefficients and an evaluation point.
- Evaluates the polynomial using Horner's method.
- Prints the last computed result using the board's UART/console:
  - Example line: "Last float result: 3.750025"

Project layout
- src/
  - main.c — core implementation: random coefficient generation, Horner evaluation, simple PRNG.
- platformio.ini — PlatformIO project configuration.
- README.md — this file.

Key parameters (edit src/main.c)
- DEGREE — polynomial degree (currently 10).
- NUM_TRIALS — number of random polynomials to evaluate (currently 1000).
- MIN_COEF / MAX_COEF — range for polynomial coefficients.
- MIN_EVAL / MAX_EVAL — range for evaluation point.
- The PRNG is a simple xorshift32 seeded via seed_prng(1) in main.c; change the seed to alter reproducibility.

Build (PlatformIO CLI)
- From repository root:
  - pio run -d Projects/horner

Build using Docker (reproducible)
- Build image (repo root):
  - docker build -t fphub-pio:latest .
- Run build inside container:
  - docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/horner
- On Windows use the equivalent mount syntax (see repository README).

Run / Inspect output
- If target exposes a serial console, open PlatformIO monitor:
  - pio device monitor -d Projects/horner -b 115200
- If running as a host/simulated target, inspect the build output (pio run) for printed lines.

Notes:
- The example uses a deterministic PRNG seeded in main.c. For repeatable runs, set the seed to a fixed value; for varied tests, seed with a changing value (e.g., a timer or host-supplied value).
- The `-ffp-contract=off` compiler flag is used to disable floating-point contraction (e.g., fused multiply-add, FMA). This ensures that floating-point operations are not combined into a single instruction, which is useful for testing individual floating-point instructions. If you want to test the behavior with FMA enabled, feel free to remove this flag from the build configuration in platformio.ini file.
