`libwow64fex.dll` is a modified build of FEX-2609 (commit 395b132f346b1a45def246d10c52245edba1ef02).

- `autorun/`: the Switch port's changes, unmodified from autorunhq/autorun commit c8abf82d, `horizon-wine/fex/` (LGPL 2.1 or later).
- `cpu-faults.patch`: changes made for this project on 2026-12-29 by Jacob7122 with Claude, to how CPU faults are raised and resumed. MIT for the
  parts that change FEX; LGPL 2.1 or later for the parts that change Autorun's code.
- `build.sh` builds the DLL from these. `licenses/` has the texts for FEX, Autorun and the libraries FEX includes.
