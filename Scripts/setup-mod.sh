#!/bin/bash

# Detect Linux and architecture, map to platform suffix, support x86_64, aarch64/arm64, armv7l
if [ "$(uname -s)" != "Linux" ]; then
    echo "Not running on Linux. Exiting."
    exit 1
fi

ARCH="$(uname -m)"
case "$ARCH" in
    x86_64)
        PLATFORM="linux-x64"
        ;;
    aarch64|arm64)
        PLATFORM="linux-arm64"
        ;;
    armv7l|armv7)
        PLATFORM="linux-arm"
        ;;
    *)
        echo "Unsupported architecture: $ARCH. Exiting."
        exit 1
        ;;
esac

echo "Running on Linux ($ARCH). Proceeding with platform: $PLATFORM"

# Toolchain version and asset naming
# Query GitHub for latest release tag and derive version (requires jq)
if command -v jq >/dev/null 2>&1; then
    TAG=$(curl -s https://api.github.com/repos/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/latest | jq -r '.tag_name')
else
    echo "jq is required to determine latest release tag. Please install jq and re-run."
    exit 1
fi

if [ -z "$TAG" ] || [ "$TAG" = "null" ]; then
    echo "Failed to fetch latest tag from GitHub. Exiting."
    exit 1
fi




VERSION="${TAG#v}"
BASE_NAME="xpack-riscv-none-elf-gcc-${VERSION}"
FILENAME="${BASE_NAME}-${PLATFORM}.tar.gz"
TAR_FILE="/tmp/${FILENAME}"
URL="https://github.com/xpack-dev-tools/riscv-none-elf-gcc-xpack/releases/download/${TAG}/${FILENAME}"

# Download toolchain tarball to /opt
if [ ! -f "$TAR_FILE" ]; then
    echo "Downloading toolchain from $URL..."
    wget -q --show-progress "$URL" -O "$TAR_FILE" || { echo "Download failed"; exit 1; }
else
    echo "Toolchain tarball already exists: $TAR_FILE"
fi


# Define toolchain directory
TOOLCHAIN_DIR="$HOME/.platformio/packages/toolchain-riscv"

# Backup existing folders (subdirectories) to a bak folder, leaving files (like JSON) intact
if [ -d "$TOOLCHAIN_DIR" ]; then
    echo "Backing up existing folders in $TOOLCHAIN_DIR to $TOOLCHAIN_DIR.bak..."
    BAK_DIR="$TOOLCHAIN_DIR.bak"
    mkdir -p "$BAK_DIR"
    # Move all subdirectories to bak (assumes JSON is a file directly in TOOLCHAIN_DIR)
    mv "$TOOLCHAIN_DIR"/*/ "$BAK_DIR"/ 2>/dev/null || echo "No subdirectories to move."
else
    echo "Toolchain directory does not exist: $TOOLCHAIN_DIR. Creating it..."
    mkdir -p "$TOOLCHAIN_DIR"
fi

# Extract new toolchain
echo "Extracting new toolchain to $TOOLCHAIN_DIR..."
tar -xzf "$TAR_FILE" -C "$TOOLCHAIN_DIR" --strip-components=1

# Replace "riscv64-unknown" by "riscv-none" in main.py with backup
MAIN_PY="$HOME/.platformio/platforms/chipsalliance/builder/main.py"
if [ -f "$MAIN_PY" ]; then
    echo "Modifying $MAIN_PY (backup created as $MAIN_PY.bak)..."
    sed -i.bak 's/riscv64-unknown/riscv-none/g' "$MAIN_PY"
else
    echo "Warning: $MAIN_PY not found"
fi

# Modify march field in swervolf_nexys.json with backup
BOARD_JSON="$HOME/.platformio/platforms/chipsalliance/boards/swervolf_nexys.json"
if [ -f "$BOARD_JSON" ]; then
    echo "Modifying $BOARD_JSON (backup created as $BOARD_JSON.bak)..."
    sed -i.bak 's/"march": "rv32imac"/"march": "rv32imc_zicsr_zfinx"/g' "$BOARD_JSON"
else
    echo "Warning: $BOARD_JSON not found"
fi

# Done
echo "Script completed."

