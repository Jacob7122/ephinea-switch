# The changed CorkDeck

`wine-nx-runtime.nro` (in this project's releases) and `dinput8.dll` are modified builds of [CorkDeck](https://github.com/plv890/CorkDeck) 0.6, commit
`47f902a33e2496b73c06024e0601be8627bd0060`. Changed for this project on 2026-12-29 and 2026-12-30 by Jacob7122 with Claude. The changes are under the
licences of the files they change. This is not a CorkDeck release: please don't send its problems to CorkDeck.

| | applies to |
|---|---|
| `corkdeck-0.6-ephinea.patch` | CorkDeck, commit above (`git apply`) |
| `mesa-import-big-pages.patch`, `mesa-nvk-direct-ubo.patch` | [mesa-switch](https://github.com/danfromtico/mesa-switch), commit `d4a00ea0ab3f59afb967cc5d779e4263d237bd77` |
| `../dxvk/dxvk-draw-merge.patch` | [DXVK](https://github.com/doitsujin/dxvk), commit `878473ba`; gives `d3d9-merge.dll` |

## Build

1. Follow CorkDeck's `BUILDING.md` with its pinned container, `ghcr.io/autorunhq/switch-dev:2026.10.01`, after applying the CorkDeck patch.
2. Build mesa-switch with CorkDeck's own `release-support/mesa-switch` changes and the two patches here. In our build only the changed Mesa objects were
   replaced in the container's `libvulkan.a` and `libEGL.a`. Point `WINE_NX_MESA_SWITCH_DIR` at the folder with the libraries.
3. `cmake --build horizon-wine/build-switch-amd64 --target wine-nx-runtime-nro`; `dinput8.dll` comes from the `i386` Wine build.
4. DXVK: a 32-bit release build of `d3d9.dll` with llvm-mingw 20260505.

Tests are in `horizon-wine/tests/check_*.py`.

## Switches

An empty file with one of these names in `switch/wine/` turns a change off: `vk-small-pages.txt`, `vk-old-ubo.txt`, `vk-old-vertex-ubo.txt` (graphics
driver), `cpu-split-off.txt`, `gpu-profile-off.txt` (measurements in the log).
