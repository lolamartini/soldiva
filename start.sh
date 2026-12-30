#!/bin/sh
# Starts Solderbird on macOS and Linux.
cd "$(dirname "$0")" || exit 1
exec python3 server.py --open
