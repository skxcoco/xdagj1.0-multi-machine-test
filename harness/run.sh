#!/bin/bash
set -e
cd "$(dirname "$0")"
JAR="${XDAG_JAR:-xdagj-1.0.0-executable.jar}"
VER="${XDAG_VERSION:-1.0.0}"
export XDAGJ_WALLET_PASSWORD="${XDAGJ_WALLET_PASSWORD:-xrctestpass}"
exec java --add-opens java.base/java.nio=ALL-UNNAMED --add-opens java.base/sun.nio.ch=ALL-UNNAMED \
  -Xms512m -Xmx2g -XX:+ExitOnOutOfMemoryError -XX:+UseZGC \
  -Dxdagj.version="$VER" -cp ".:$JAR" io.xdag.Bootstrap -d "$@"
