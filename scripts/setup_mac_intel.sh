#!/usr/bin/env bash
set -euo pipefail

echo "[ikaliMCP] macOS Intel setup starting..."

# Detect architecture
ARCH=$(uname -m)
if [[ "$ARCH" != "x86_64" ]]; then
  echo "This script targets macOS Intel (x86_64). Detected: $ARCH" >&2
  echo "For Apple Silicon, adjust Homebrew prefix and Docker settings accordingly." >&2
fi

# Ensure Command Line Tools
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Installing Command Line Tools..."
  xcode-select --install || true
  echo "Please complete the Command Line Tools installation if prompted."
fi

# Install Homebrew if missing
if ! command -v brew >/dev/null 2>&1; then
  echo "Installing Homebrew..."
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  export PATH="/usr/local/bin:/usr/local/sbin:$PATH"
fi

echo "Ensuring Docker Desktop is installed..."
brew install --cask docker >/dev/null 2>&1 || true

echo "Launching Docker Desktop..."
open -a Docker || true

echo -n "Waiting for Docker engine to become ready"
for i in {1..60}; do
  if docker info >/dev/null 2>&1; then
    echo "\nDocker is ready."
    break
  fi
  echo -n "."
  sleep 2
  if [[ $i -eq 60 ]]; then
    echo "\nDocker did not become ready in time. Please open Docker Desktop manually and re-run." >&2
    exit 1
  fi
done

# Determine build context
BUILD_DIR="${1:-}"
if [[ -z "$BUILD_DIR" ]]; then
  if [[ -f "Dockerfile" && -f "ikaliMCP_server.py" ]]; then
    BUILD_DIR="."
  elif [[ -n "${REPO_URL:-}" ]]; then
    TMPDIR=$(mktemp -d)
    echo "Cloning repo from REPO_URL into $TMPDIR ..."
    git clone "$REPO_URL" "$TMPDIR/ikaliMCP" >/dev/null
    BUILD_DIR="$TMPDIR/ikaliMCP"
  else
    echo "No local repo found. Provide a build directory or set REPO_URL env var." >&2
    echo "Example: REPO_URL=git@github.com:you/ikaliMCP.git bash scripts/setup_mac_intel.sh" >&2
    exit 1
  fi
fi

echo "Building Docker image from: $BUILD_DIR"
docker build -t ikaliMCP-mcp-server "$BUILD_DIR"

echo "Running container self-check..."
docker run --rm ikaliMCP-mcp-server python3 /app/self_check.py || true

cat <<EOF

Done. If self-check shows Missing tools, rebuild or verify packages.
Run the MCP server image as needed. Example:

  docker run --rm -it ikaliMCP-mcp-server

EOF

