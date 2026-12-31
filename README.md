# Unofficial Switch setup for Ephinea PSOBB

**Unofficial fan project. Not made, endorsed or supported by Ephinea or Sega. Phantasy Star Online is a trademark of Sega.**

Builds a Switch package for **Phantasy Star Online Blue Burst (Ephinea)** from your own copy of the game. It is meant to run
on the console itself, without Linux and without streaming, through a changed version of [CorkDeck](https://github.com/plv890/CorkDeck) 0.6 (Wine for
Switch homebrew) and of its x86 translator, FEX.

> **Status: playable on the one console it was tested on**, a first-generation Switch with firmware 22.1.0 and Atmosphère 1.12.3.
> The unmodified game starts, plays with the controller, signs in and plays online. With low graphics (the default here) and raised clocks
> it holds the game's own 30 FPS in most places and about 13 in a crowded lobby. Expect less at normal clocks. Other firmware versions and
> the V2, Lite and OLED models are **untested**: reports are welcome.

Also not affiliated with Nintendo or CorkDeck. No game files are included, and none are changed. Please don't bother the
Ephinea team with problems from this setup.

## You need

- A Switch that already runs Atmosphère from an emuMMC (CorkDeck requires one and warns of bans), with the versions [CorkDeck 0.6](https://github.com/plv890/CorkDeck/releases/tag/v0.6) asks for
  (32-bit games like this one need its boot patches, made for Atmosphère 1.12.3. That release supports firmware up to 23.6.0, and older
  firmware can stay as it is. Older or newer Atmosphère versions do not fit these patches)
- An installed, updated Ephinea client: the folder with `PsoBB.exe` and `ephinea.dll`
- Python 3.8 or newer on Linux, Windows or macOS, and about 3 GB of free space on the PC and on the SD card

**Back up the SD card first**, `atmosphere` and `bootloader` above all.

## Build the package

Download this project (Code > Download ZIP, or `git clone`), unpack it and open the exporter window:

- **Windows:** install [Python](https://www.python.org/downloads/), then double-click `gui.pyw`
- **Linux and macOS:** `python3 gui.pyw` (it needs tkinter: `python3-tk` on Debian and Ubuntu, `tk` on Arch)

![The exporter window](docs/gui.png)

It builds the package, checks the SD card and has the steps for installing and launching the game. Without a window:

```
python3 export.py "/path/to/EphineaPSO" switch-package
```

On Windows: `py export.py "C:\path\to\EphineaPSO" switch-package`

It downloads CorkDeck 0.6 and its Windows components from their official places and the changed CorkDeck from this project's
[release](https://github.com/Jacob7122/ephinea-switch/releases/latest), checks every checksum, adds the fixed translator and copies the
game files that are needed. Saved logins, chat logs and screenshots are left out. **The result contains your copy of the game, so don't share it.**

**Experimental** (a tick box in the window): `python3 export.py --merge-draws "/path/to/EphineaPSO" switch-package` uses a DXVK that joins small draws, meant for the
crowded lobby. It drew the same pictures as the original in 15,545 test scenes on a PC, but has **not been tried on a console yet**. To go
back, delete `switch/wine/dxvk-experiment.conf` on the card and copy `drive_c/dxvk/d3d9-original.bin` over `d3d9.dll` beside it.

## Put it on the Switch

1. **If the card already has a `switch/wine` folder** (CorkDeck or Autorun), rename that folder first. Copying over it would replace its
   settings and mix versions.
2. Copy the `switch` folder from `switch-package` to the root of the SD card and **merge** it with the one there. On a Mac, don't choose
   "Replace" in Finder: it can delete the card's own `switch` folder.
3. Compare the card with the package: `python3 export.py --check switch-package /path/to/SD-card`
   (Windows: `py export.py --check switch-package E:\`). If a file differs, check again before copying it: card readers can misread.
4. Follow [STEPS.md](STEPS.md) on the console.

## What was wrong

Ephinea's client causes CPU errors on purpose while starting (division by zero, for example) and carries on from its own handlers.
FEX did not behave like a real CPU there, so the game closed before opening a window. `fex/cpu-faults.patch` contains
general corrections, found with our own small test programs and by reading FEX's source, not by changing or picking apart the game:

- `DIV`/`IDIV` by zero or with overflow raise an error (based on [FEX PR 6182](https://github.com/FEX-Emu/FEX/pull/6182))
- debug registers survive an exception; x87 and MXCSR state is passed to handlers correctly
- `int n` reports the right error, and the carry flag is right after a memory fault
- full self-modifying code checks no longer hang on invalid instructions

It has to run with `FEX_SMCCHECKS=mtrack`: with CorkDeck's default, `none`, the game did not open in our test. The exporter sets it for this
game, along with the faster, reduced x87 precision. `fex/build.sh` rebuilds the DLL from source.

On the console, CorkDeck 0.6 itself also stopped the game (runtime errors 255 and 217, then a black screen). `corkdeck/` has the changes that
fixed this: missing Wine server requests (window hooks, processes, windows), 32-bit thread contexts, message boxes that were invisible under
DXVK, sockets, locks, a controller stick that rested off centre, and faster graphics memory and shader constants. See
[corkdeck/BUILD.md](corkdeck/BUILD.md).

Known gaps: hardware breakpoints do not fire, `FXRSTOR` can misplace x87 registers, and x87 values can be lost when an error happens in
the middle of a calculation.

## Files

| | |
|---|---|
| `gui.pyw` | the exporter window, with the instructions |
| `export.py` | the exporter itself |
| `fex/` | patch, build script and the built `libwow64fex.dll` |
| `corkdeck/` | patches for CorkDeck 0.6 and its graphics driver, how to build them, and the built `dinput8.dll` |
| `dxvk/` | the experimental patch that joins small draws |
| `setup/` | `ephinea-setup.exe` and its source: writes the game's default settings and Windows 7 mode, only where missing |

## Licences and credits

The scripts and `setup/` are MIT. `libwow64fex.dll` is a modified [FEX](https://github.com/FEX-Emu/FEX) (MIT) with the Switch port's changes
from [Autorun](https://github.com/autorunhq/autorun) (LGPL 2.1 or later): see [fex/NOTICE.md](fex/NOTICE.md). `wine-nx-runtime.nro` and `dinput8.dll` are a modified
CorkDeck, under CorkDeck's own licences (Wine LGPL 2.1 or later, LSFG-VK GPL 3.0 and others; the texts are in `switch/wine/licenses` of the
package): see [corkdeck/BUILD.md](corkdeck/BUILD.md) for the source. DXVK is under the zlib licence. CorkDeck's other files and the Windows components are downloaded from their own projects under their own licences. Thanks to the FEX, Wine, DXVK, Mesa, mesa-switch, Autorun and CorkDeck authors, and
to deltapath-eric for the [public report](https://github.com/ptitSeb/box64/issues/4304) that pointed the way.
