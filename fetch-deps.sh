#!/bin/bash
# Fetch official Finb/bark-server release binaries for the x86 and arm baselines.
# Usage: bash fetch-deps.sh [version]   (default: 2.4.1)
set -euo pipefail
cd "$(dirname "$0")"
VER="${1:-2.4.1}"

fetch_arch() {
  local asset="$1" dest="$2"
  local url="https://github.com/Finb/bark-server/releases/download/v${VER}/${asset}"
  local tmp
  tmp="$(mktemp -d)"
  echo "Downloading ${url} ..."
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 20 "$url" -o "$tmp/bark-server"
  else
    wget -q "$url" -O "$tmp/bark-server"
  fi
  mkdir -p "${dest}/app/bin"
  cp -f "$tmp/bark-server" "${dest}/app/bin/bark-server"
  chmod 755 "${dest}/app/bin/bark-server"
  rm -rf "$tmp"
  echo "Installed bark-server v${VER} (${asset}) into ${dest}/app/bin/"
}

# x86_64: upstream linux/amd64 release binary
# ARM64: upstream aarch64 build (published as bark-server_linux_armv8)
fetch_arch bark-server_linux_amd64 x86
fetch_arch bark-server_linux_armv8 arm
