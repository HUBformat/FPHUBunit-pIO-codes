FROM ubuntu:24.04

LABEL version="1.0.0"

ENV DEBIAN_FRONTEND=noninteractive \
    LC_ALL=C.UTF-8 \
    LANG=C.UTF-8 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_BREAK_SYSTEM_PACKAGES=1

# Workspace
RUN mkdir -p /opt/workspace
WORKDIR /opt/workspace

COPY ./Scripts/setup-mod.sh /opt/setup-mod.sh

# Install system deps and PlatformIO in a single layer
RUN apt-get update -qq && \
    apt-get install -y -qq --no-install-recommends \
      ca-certificates \
      build-essential \
      git \
      python3 \
      python3-venv \
      python3-pip \
      python3-dev \
      gcc \
      g++ \
      cmake \
      ninja-build \
      make \
      curl \
      unzip \
      xz-utils \
      libffi-dev \
      libssl-dev \
      libncurses-dev \
      ccache \
      jq \
      wget \
    && python3 -m pip install --no-cache-dir platformio \
    && apt-get clean && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Ensure PlatformIO venv is on PATH for subsequent pio commands
ENV PATH="/root/.platformio/penv/bin:${PATH}"

# Install CHIPS Alliance platform and optionally prefetch toolchains
RUN pio platform install chipsalliance && \
    pio --version && \
    pio platform show chipsalliance && \
    mkdir -p /opt/bootstrap && \
    printf "[env:swervolf_nexys]\nplatform = chipsalliance\nboard = swervolf_nexys\nframework = wd-riscv-sdk\n" > /opt/bootstrap/platformio.ini && \
    cd /opt/bootstrap && pio pkg update && pio run || true

# Apply mods using the supplied script
RUN chmod +x /opt/setup-mod.sh && /opt/setup-mod.sh

ENTRYPOINT ["pio"]
CMD ["--help"]
