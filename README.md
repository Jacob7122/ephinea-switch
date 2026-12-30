# Unofficial Switch setup for Ephinea PSOBB

**Unofficial fan project. Not made, endorsed or supported by Ephinea or Sega. Phantasy Star Online is a trademark of Sega.**

Builds a Switch package for **Phantasy Star Online Blue Burst (Ephinea)** from your own copy of the game. It is meant to run
on the console itself, without Linux and without streaming, through [CorkDeck](https://github.com/plv890/CorkDeck) (Wine for Switch homebrew) and a
fixed version of its x86 translator, FEX.

> **Status: experimental.** The unmodified game reaches its title screen with these FEX fixes on an *emulated* ARM processor of the
> Switch's type (Cortex-A57, Linux). The Switch build in `fex/` is made from the same patch, but **nobody has confirmed it on a real
> console yet**. Speed, login and online play are untested.

Also not affiliated with Nintendo or CorkDeck. No game files are included, and none are changed. Please don't bother the
Ephinea team with problems from this setup.

## You need

- A Switch that already runs Atmosphère from an emuMMC (CorkDeck requires one and warns of bans), with the versions [CorkDeck 0.6](https://github.com/plv890/CorkDeck/releases/tag/v0.6) asks for
  (32-bit games like this one need its boot patches, made for Atmosphère 1.12.3)
- An installed, updated Ephinea client: the folder with `PsoBB.exe` and `ephinea.dll`
- Python 3.8 or newer on Linux, Windows or macOS, and about 3 GB of free space on the PC and on the SD card

**Back up the SD card first**, `atmosphere` and `bootloader` above all.

## Build the package

Download this project (Code > Download ZIP, or `git clone`), open a terminal in it and run:

```
python3 export.py "/path/to/EphineaPSO" switch-package
```

On Windows: `py export.py "C:\path\to\EphineaPSO" switch-package`

It downloads CorkDeck 0.6 and its Windows components from their official places, checks every checksum, adds the fixed translator and
copies the game files that are needed. Saved logins, chat logs and screenshots are left out. **The result contains your copy of the
game, so don't share it.**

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
game, along with full x87 precision. `fex/build.sh` rebuilds the DLL from source.

Known gaps: hardware breakpoints do not fire, `FXRSTOR` can misplace x87 registers, and x87 values can be lost when an error happens in
the middle of a calculation.

## Files

| | |
|---|---|
| `export.py` | the exporter |
| `fex/` | patch, build script and the built `libwow64fex.dll` |
| `setup/` | `ephinea-setup.exe` and its source: writes the game's default settings and Windows 7 mode, only where missing |

## Licences and credits

The scripts and `setup/` are MIT. `libwow64fex.dll` is a modified [FEX](https://github.com/FEX-Emu/FEX) (MIT) with the Switch port's changes
from [Autorun](https://github.com/autorunhq/autorun) (LGPL 2.1 or later): see [fex/NOTICE.md](fex/NOTICE.md). CorkDeck and the Windows
components are downloaded from their own projects under their own licences. Thanks to the FEX, Wine, Autorun and CorkDeck authors, and
to deltapath-eric for the [public report](https://github.com/ptitSeb/box64/issues/4304) that pointed the way.
