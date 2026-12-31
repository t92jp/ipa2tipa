#!/bin/sh
# Build the web app into <repo>/out/ipa2tipa (used by Cloudflare Workers Builds).
#
#   sh rs/app/build.sh
#
# Installs Rust and the dx CLI matching the dioxus version in rs/Cargo.lock
# when they are missing (as on a fresh build machine).
set -eu

cd "$(dirname "$0")"
root=../..

if ! command -v cargo >/dev/null 2>&1; then
    curl -sSf https://sh.rustup.rs | sh -s -- -y
    . "$HOME/.cargo/env"
fi
rustup target add wasm32-unknown-unknown

if ! command -v dx >/dev/null 2>&1; then
    version=$(grep -A1 '^name = "dioxus"$' ../Cargo.lock | tail -1 | cut -d'"' -f2)
    curl -sSfL "https://github.com/DioxusLabs/dioxus/releases/download/v$version/dx-x86_64-unknown-linux-gnu.tar.gz" \
        | tar xz -C "$HOME/.cargo/bin"
fi

dx build --release --platform web

rm -rf "$root/out"
mkdir -p "$root/out"
cp -r ../target/dx/ipa2tipa-app/release/web/public "$root/out/ipa2tipa"
