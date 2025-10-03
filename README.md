# FPHUBunit-pIO-examples

Software examples showing how to use FPHUBunit with ZFINX and the custom HUB FPU via PlatformIO and Docker. This repository hosts PlatformIO projects, build scripts, documentation and a Docker setup to demonstrate compiling and running floating-point code on RVFPGA using the ZFINX extension and the custom FPU added in FPHUBunit.

## Repository goals
- Provide small, focused PlatformIO example projects that exercise FPHUBunit + ZFINX + custom FPU.
- Supply a Docker image and scripts to produce a reproducible build environment, with updated GCC to provide support for ZFINX.
- Document how to adapt PlatformIO project files so toolchains and board/platform settings match the FPHUBunit changes.
- Collect notes and references.

## Contents
- Projects/ — PlatformIO example projects (helloworld, horner, neural)
- Scripts/ — Files to apply required modifications to platformIO configuration
- Dockerfile — Build environment with PlatformIO and CHIPS Alliance platform preinstalled
- README.md — this file

Each Project folder contains a self-contained PlatformIO project. See individual project README files for project-specific notes.

## Quickstart — using Docker
1. Build the image (same command for Linux / PowerShell / CMD):
   ```
   docker build -t fphub-pio:latest .
   ```
2. Run PlatformIO inside container, mounting the repo:
   - Linux (recommended):
     ```
     docker run --rm -it -v "$(pwd)":/opt/workspace fphub-pio:latest run -d Projects/helloworld
     ```
   - PowerShell:
     ```
     docker run --rm -it -v ${PWD}:/opt/workspace fphub-pio:latest run -d Projects/helloworld
     ```
   - CMD:
     ```
     docker run --rm -it -v %cd%:/opt/workspace fphub-pio:latest run -d Projects\helloworld
     ```

Notes:
- The Dockerfile runs Scripts/setup-mod.sh to apply local modifications (see that script for details).
- The image installs PlatformIO and the chipsalliance platform; initial downloads (including an updated GCC toolchain required for ZFINX) can be large and may take some time.
- Ensure proper ownership of the `.pio` folder when mixing Docker and native PlatformIO to prevent permission errors.

## Local development (without Docker)
1. Install PlatformIO (CLI) or use the PlatformIO IDE:
    - CLI:
      ```
      python -m pip install platformio
      ```
    - IDE:
      Install the PlatformIO extension for Visual Studio Code, open this repository, and use the PlatformIO toolbar to build/run projects via the GUI.
2. Run the setup script to apply required modifications (Linux only):
    ```
    ./Scripts/setup-mod.sh
    ```
3. From repo root, build the example project (CLI):
    ```
    pio run -d Projects/helloworld
    ```

## Troubleshooting
- If you encounter errors compiling the provided code examples, please verify that the `setup-mod.sh` script was executed successfully. Check that the modified folders and directories contain both the expected files and backup files created by the script.
- Network issues during toolchain fetch: rerun the Docker bootstrap steps or use local cache.


## References
- See [FPHUBunit repo](https://github.com/HUBformat/FPHUBunit) for hardware/FPU implementation details.
- CHIPS Alliance PlatformIO platform and WD SDK docs for toolchain and board specifics.

![Logos of the Spanish Government, European Union NextGenerationEU, Spanish Recovery and Resilience Plans, and Spanish State Research Agency.](https://github.com/HUBformat/.github/raw/main/profile/res/MICIU+NextG+PRTR+AEI.svg)&nbsp;