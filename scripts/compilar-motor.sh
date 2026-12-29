#!/bin/bash
# Ejecutar tras compilar-reims.sh con el mismo directorio de trabajo.
set -euo pipefail
repo=$(realpath "$1")
cd "$repo"
test -f target/debug/libreims_vgpu_c.a
export RUSTUP_TOOLCHAIN=nightly-2026-11-03 CARGO_PROFILE_DEV_DEBUG=0 CMAKE_TOOLCHAIN_FILE="$repo/wayland.cmake"
cargo build --locked --bin reims-vgpu-compile -j4
mkdir -p local/{pc,qemu}
if [[ ! -d local/util/.git ]]; then
 git init -q local/util
 git -C local/util fetch --depth 1 https://github.com/steelbrain/reims-util 7867384c0ab703b4c6aae36cbbb1a35fcffc8321
 git -C local/util checkout --detach FETCH_HEAD
fi
cargo build --locked --manifest-path local/util/Cargo.toml -j2
cat >local/pc/reims-vgpu.pc <<PC
Name: reims-vgpu
Description: MacBoot
Version: 0.1.0
Libs: -L$repo/target/debug -l:libreims_vgpu_c.a
Libs.private: -ludev -lgcc_s -lutil -lrt -lpthread -lm -ldl -lc
Cflags: -I$repo/crates/reims-vgpu-c/include
PC
export PKG_CONFIG_PATH="$repo/local/pc:${PKG_CONFIG_PATH:-}"
cd local/qemu
"$repo/vendor/qemu/configure" --target-list=x86_64-softmmu --without-default-features --enable-tools --enable-pixman --enable-kvm --enable-reims-vgpu --enable-slirp --enable-libusb --disable-docs --disable-tests --disable-werror --disable-rust --disable-tcg --extra-cflags=-O1 --disable-debug-info
ninja -j6 qemu-system-x86_64 qemu-img
