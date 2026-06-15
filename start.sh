#!/usr/bin/env bash
# Multi-Agent AI Research Assistant — shell entry point
# Usage: ./start.sh [--backend] [--frontend] [--stop] [--no-ollama]
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$SCRIPT_DIR/start.py" "$@"
