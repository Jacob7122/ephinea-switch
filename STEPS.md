# First start on the console

1. If CorkDeck is new on this console, follow [its own guide](https://github.com/plv890/CorkDeck/blob/main/docs/INSTALL.md) for the HOME entry and the boot
   patches. This game needs both. If your Atmosphère or Hekate files are customized, read what the boot step changes first: it
   replaces boot files.
2. Start the console through CorkDeck's boot entry and open CorkDeck from its **HOME menu icon**.
3. The Windows components are already on the card. Ignore "Windows DLL updates available": it shows because our translator differs from
   the stock one. **Never choose Update or Verify files** in Maintenance > Windows components, and skip new CorkDeck versions for now.
   Otherwise the stock translator can come back, and it cannot start this game. If that happened, copy `fex/libwow64fex.dll` to
   `switch/wine/drive_c/windows/system32/` again.
4. Library > X > "Add a program from the card" > `drive_c/EphineaPSO/ephinea-setup.exe`. Play it once, and press OK at "Ready".
5. Add `PsoBB.exe` from the same folder and play it. Leave the translator on FEX. The first start can take minutes.

| | |
|---|---|
| On-screen keyboard | Minus + right stick click |
| Leave the game | hold + and − for about a second |

If it closes or hangs: Settings > Diagnostics > Developer mode, try again, and look in `switch/wine/logs` and `switch/wine/reports`.
Read a log before you post it, and take out anything personal. If the game remembers your login, it is stored on the SD card: never
share `switch/wine`.

Reports from real consoles are very welcome: say which Switch model, firmware and Atmosphère version, and how far it got.
