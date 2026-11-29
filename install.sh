#!/usr/bin/env bash
# One-command guided install: see docs/work/06-terminal-installer. Same as `make install`.
exec bash "$(dirname "$0")/scripts/install.sh" "$@"
