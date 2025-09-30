#!/usr/bin/env bash
set -euo pipefail

echo "[ikaliMCP] macOS Intel setup (no Homebrew) starting..."

ARCH=$(uname -m)
if [[ "$ARCH" != "x86_64" ]]; then
  echo "This script targets macOS Intel (x86_64). Detected: $ARCH" >&2
  echo "For Apple Silicon, this URL and steps differ." >&2
fi

DOCKER_DMG_URL=${DOCKER_DMG_URL:-"https://desktop.docker.com/mac/main/amd64/Docker.dmg"}
TMPDIR=$(mktemp -d)
DMG="$TMPDIR/Docker.dmg"

echo "Downloading Docker Desktop DMG (Intel) from: $DOCKER_DMG_URL"
curl -fL "$DOCKER_DMG_URL" -o "$DMG"

echo "Mounting DMG..."
hdiutil attach -nobrowse -quiet "$DMG"
VOLUME=$(ls -d /Volumes/Docker* 2>/dev/null | head -n1 || true)
if [[ -z "$VOLUME" || ! -d "$VOLUME" ]]; then
  echo "Failed to mount Docker DMG. Exiting." >&2
  exit 1
fi

if pgrep -x "Docker" >/dev/null 2>&1; then
  echo "Stopping running Docker app..."
  osascript -e 'tell application "Docker" to quit' || true
fi

echo "Installing Docker.app to /Applications (requires sudo)..."
sudo /usr/bin/ditto "$VOLUME/Docker.app" /Applications/Docker.app

echo "Unmounting DMG..."
hdiutil detach "$VOLUME" -quiet || true

echo "Clearing quarantine flag..."
sudo xattr -dr com.apple.quarantine /Applications/Docker.app || true

echo "Launching Docker Desktop..."
open -a /Applications/Docker.app || open -a Docker || true

echo -n "Waiting for Docker engine to become ready"
for i in {1..90}; do
  if docker info >/dev/null 2>&1; then
    echo "\nDocker is ready."
    break
  fi
  echo -n "."
  sleep 2
  if [[ $i -eq 90 ]]; then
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
    TMPCLONE=$(mktemp -d)
    echo "Cloning repo from REPO_URL into $TMPCLONE ..."
    git clone "$REPO_URL" "$TMPCLONE/ikaliMCP" >/dev/null
    BUILD_DIR="$TMPCLONE/ikaliMCP"
  else
    echo "No local repo found. Provide a build directory or set REPO_URL env var." >&2
    echo "Example: REPO_URL=git@github.com:you/ikaliMCP.git bash scripts/setup_mac_intel_no_brew.sh" >&2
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

