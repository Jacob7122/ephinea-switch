#!/bin/bash
# Rebuilds libwow64fex.dll from source: build.sh OUTPUT_FOLDER   (Linux x86_64, needs podman or docker)
# FEX-2609, the Switch patches CorkDeck's build uses (from Autorun), then cpu-faults.patch.
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; out=$(cd "$1" && pwd)
run=$(command -v podman || command -v docker)
"$run" run --rm -i -v "$here:/in:ro,z" -v "$out:/out:z" ubuntu:24.04 bash -eu <<'S'
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq git cmake ninja-build python3 curl xz-utils ca-certificates pkg-config >/dev/null
V=llvm-mingw-20260505-ucrt-ubuntu-22.04-x86_64; FEX=395b132f346b1a45def246d10c52245edba1ef02
mkdir /w; cd /w
curl -fsSL -O https://github.com/mstorsjo/llvm-mingw/releases/download/20260505/$V.tar.xz
echo "986d7beef2f6d7e2f3939a1d04ac8746d614e7014557961e7e0d381d7bc5fdcd  $V.tar.xz" | sha256sum -c --quiet
tar xJf $V.tar.xz
export PATH=/w/$V/bin:$PATH
cp -r /in/autorun abi
git init -q fex; cd fex; git fetch -q --depth=1 https://github.com/FEX-Emu/FEX.git $FEX; git checkout -q --detach FETCH_HEAD
git apply /w/abi/horizon.patch; git apply /in/cpu-faults.patch
git submodule update -q --init --depth=1 External/fmt External/xxhash External/range-v3 External/unordered_dense External/rpmalloc Source/Common/cpp-optparse
cmake -S . -B /w/b -G Ninja -DCMAKE_TOOLCHAIN_FILE=/w/fex/Data/CMake/toolchain_mingw.cmake -DMINGW_TRIPLE=aarch64-w64-mingw32 \
    -DCMAKE_BUILD_TYPE=Release -DOVERRIDE_VERSION=FEX-2609 -DOVERRIDE_HASH=$FEX -DENABLE_LTO=OFF -DBUILD_TESTING=OFF \
    -DBUILD_FEXCONFIG=OFF -DENABLE_JEMALLOC_GLIBC_ALLOC=OFF -DENABLE_OFFLINE_TELEMETRY=OFF -DTUNE_CPU=none \
    -DFEX_HORIZON=ON -DFEX_HORIZON_ABI_DIR=/w/abi >/dev/null
cmake --build /w/b --target wow64fex -j "$(( ($(nproc) + 1) / 2 ))" | tail -1
llvm-strip --strip-debug -o /out/libwow64fex.dll /w/b/Bin/libwow64fex.dll; sha256sum /out/libwow64fex.dll
S
