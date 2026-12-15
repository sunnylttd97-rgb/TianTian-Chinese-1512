#!/bin/bash
# Chạy 天天華語 (một cổng 3000, dùng được cả trên Codespaces)
export REFLEX_TELEMETRY_ENABLED=false
reflex run --env prod --single-port "$@"
