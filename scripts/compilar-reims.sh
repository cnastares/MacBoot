#!/bin/bash
# Usa un árbol nuevo y el compilador indicado por upstream. No instala en el sistema.
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
out=$(realpath -m "${1:?Se necesita un directorio nuevo para compilar}")
mkdir "$out"
cd "$out"
git init -q
git fetch --depth 1 https://github.com/steelbrain/reims-vgpu.git 8a470a3874669f2a0e245f84462f22b402f65881
git checkout --detach FETCH_HEAD
git submodule update --init --depth 1 vendor/qemu
git apply "$base/reims-lock.patch"
export CARGO_PROFILE_DEV_DEBUG=0
export RUSTUP_TOOLCHAIN=nightly-2026-11-03
export CMAKE_TOOLCHAIN_FILE="$out/wayland.cmake"
echo 'set(SDL_X11 OFF CACHE BOOL "" FORCE)' > "$CMAKE_TOOLCHAIN_FILE"
cargo build --locked --manifest-path crates/reims-ctl/Cargo.toml -j 2
cargo build --locked -p reims-vgpu-c -j 4
cargo test --locked -p reims-vgpu-c --test exports -j 4
