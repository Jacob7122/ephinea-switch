#!/usr/bin/env python3
"""A window for export.py: builds the Switch package, checks the SD card and shows how to install and start the game.

Windows: double-click this file. Linux and macOS: python3 gui.pyw
Needs Python 3.8 or newer with tkinter (on Debian and Ubuntu: sudo apt install python3-tk)."""
import queue, re, shutil, subprocess, sys, threading
from pathlib import Path
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    sys.exit("This window needs tkinter. On Debian or Ubuntu: sudo apt install python3-tk\nOr use export.py without a window.")

HERE = Path(__file__).resolve().parent
BG, SIDE, CARD, LINE, TEXT, SOFT, ACCENT = "#0d1626", "#0a1120", "#15223a", "#26385a", "#e8eef8", "#9db0cc", "#ff9d2e"
GOOD, BAD = "#6fdc9a", "#ff7b7b"
FONT = "Segoe UI" if sys.platform == "win32" else "Helvetica Neue" if sys.platform == "darwin" else "DejaVu Sans"
MONO = "Consolas" if sys.platform == "win32" else "Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono"
SPACE = 3 * 10**9

INSTALL = """# Before you start
* Your Switch must already run Atmosphère 1.12.3 from an emuMMC. Firmware up to 23.6.0 fits that version.
* Back up the SD card, above all the folders "atmosphere" and "bootloader".
* This has been tested on one first-generation Switch only.

# 1. Connect the SD card
Put the card in the PC, or connect the Switch by USB and choose Tools > USB Tools > SD Card in Hekate.

# 2. Look for an old copy
If the card already has a folder "switch/wine" (from CorkDeck or Autorun), rename it first, for example to "wine.old".

# 3. Copy the package
Copy the "switch" folder from your package to the top of the SD card and MERGE it with the one there.
On a Mac, never choose "Replace": it can delete everything in the card's own "switch" folder.

# 4. Check the card
Use the check below. If a file differs, check once more before you copy it again: card readers can misread.

# 5. Eject the card safely
Eject it on the PC before you pull it out or leave Hekate's USB screen.
"""
LAUNCH = """# 1. Set up CorkDeck (once)
CorkDeck is the program that runs the game. Hold R while you open any Switch game to get the Homebrew Menu, and start "wine-nx-runtime".
Follow its first set-up: install the HOME menu icon, the boot patches and the Hekate entry. The game needs all three.
The boot patches replace boot files. If your Atmosphère or Hekate files are customized, read CorkDeck's own guide first.

# 2. Restart through CorkDeck's entry
Restart into Hekate, choose the CorkDeck entry, and open CorkDeck from its icon on the HOME menu. Always start it this way.

# 3. Prepare the game (once)
In CorkDeck: Library > X > "Add a program from the card" > drive_c > EphineaPSO > ephinea-setup.exe
Play it once and press OK at "Ready".

# 4. Start the game
Add PsoBB.exe from the same folder and play it. The first start can take minutes, and the first minutes of play stutter.
Then sign in with your Ephinea account in the game's own login screen.

# Controls
* Controller: works as a normal gamepad
* On-screen keyboard: Minus + right stick click, or hold two fingers on the screen
* Leave the game: hold + and - for about a second

# Important
* Never choose "Update" or "Verify files" for the Windows components, and skip new CorkDeck versions. That brings back files that cannot start this game.
* A saved login is stored on the SD card. Never share the "switch/wine" folder.
"""
HELP = """# The game closes with an error or stays black
Wait five minutes on the first start. If it still fails, check the card again on page 2: a missing or damaged file is the most common cause.

# "Start autorun from its 39-bit forwarder"
CorkDeck was opened from the Homebrew Menu. Open it from its own icon on the HOME menu.

# It stopped working after an update
Copy these files from your package to the card again:
* switch/wine/wine-nx-runtime.nro
* switch/wine/drive_c/windows/system32/libwow64fex.dll
* switch/wine/drive_c/windows/syswow64/dinput8.dll

# It is slow
Graphics start on low. On the Switch it was tested on, the game held its own limit of 30 FPS in most places with raised clocks, and about 13 in a crowded lobby. Expect less at normal clocks.

# Reporting a problem
Say which Switch model, firmware and Atmosphère version you have and how far it got. Read a log before you post it and take out anything personal.
Please don't ask the Ephinea team or CorkDeck for help with this setup: it is not theirs.
"""


def find_game():
    home, spots = Path.home(), []
    if sys.platform == "win32":
        spots = [Path(p) for p in (r"C:\EphineaPSO", r"C:\Program Files (x86)\EphineaPSO", r"C:\Program Files\EphineaPSO", r"C:\Games\EphineaPSO")]
    for base in (home / ".wine/drive_c", home / "Games"):
        for pattern in ("EphineaPSO", "*/EphineaPSO", "*/drive_c/EphineaPSO", "*/*/drive_c/EphineaPSO"):
            try:
                spots += sorted(base.glob(pattern))
            except OSError:
                pass
    return next((p for p in spots if is_game(p)), None)


def is_game(p):
    return (p / "PsoBB.exe").is_file() and (p / "ephinea.dll").is_file()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Unofficial Switch setup for Ephinea PSOBB")
        self.configure(bg=BG)
        self.geometry("980x700")
        self.minsize(820, 600)
        self.proc, self.stopping, self.lines = None, False, queue.Queue()
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TProgressbar", troughcolor=CARD, background=ACCENT, bordercolor=LINE, lightcolor=ACCENT, darkcolor=ACCENT)
        style.configure("Vertical.TScrollbar", troughcolor=BG, background=LINE, bordercolor=BG, arrowcolor=SOFT, lightcolor=LINE, darkcolor=LINE)
        style.map("Vertical.TScrollbar", background=[("disabled", CARD), ("active", SOFT)])
        self.game, self.out, self.card, self.merge = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.BooleanVar()
        found = find_game()
        self.game.set(str(found or ""))
        self.out.set(str(Path.home() / "switch-package"))
        side = tk.Frame(self, bg=SIDE, width=210)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="Ephinea PSOBB\non Switch", bg=SIDE, fg=TEXT, font=(FONT, 13, "bold"), justify="left").pack(anchor="w", padx=16, pady=(22, 2))
        tk.Label(side, text="Unofficial fan project", bg=SIDE, fg=SOFT, font=(FONT, 9)).pack(anchor="w", padx=18, pady=(0, 20))
        self.pages, self.nav = {}, {}
        for name, make in (("1  Build the package", self.build_page), ("2  Install on the card", self.install_page),
                           ("3  Launch the game", self.launch_page), ("Help", self.help_page)):
            b = tk.Button(side, text=name, anchor="w", relief="flat", bd=0, highlightthickness=0, bg=SIDE, fg=SOFT, activebackground=CARD,
                          activeforeground=TEXT, font=(FONT, 11), padx=18, pady=10, command=lambda n=name: self.show(n))
            b.pack(fill="x")
            page = tk.Frame(self, bg=BG)
            make(page)
            self.nav[name], self.pages[name] = b, page
        tk.Label(side, text="Not made, endorsed or\nsupported by Ephinea,\nSega or Nintendo.", bg=SIDE, fg=SOFT, font=(FONT, 8), justify="left").pack(side="bottom", anchor="w", padx=18, pady=16)
        self.show("1  Build the package")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self.poll)

    # --- parts ---
    def show(self, name):
        for n, page in self.pages.items():
            page.pack_forget()
            self.nav[n].configure(bg=CARD if n == name else SIDE, fg=TEXT if n == name else SOFT)
        self.pages[name].pack(side="left", fill="both", expand=True, padx=26, pady=20)

    def heading(self, page, title, text):
        tk.Label(page, text=title, bg=BG, fg=TEXT, font=(FONT, 18, "bold")).pack(anchor="w")
        about = tk.Label(page, text=text, bg=BG, fg=SOFT, font=(FONT, 10), justify="left", anchor="w", wraplength=690)
        about.pack(fill="x", pady=(4, 14))
        about.bind("<Configure>", lambda e: about.configure(wraplength=max(e.width - 8, 200)))

    def button(self, parent, text, command, main=False):
        return tk.Button(parent, text=text, command=command, relief="flat", bd=0, highlightthickness=0, padx=16, pady=7, cursor="hand2",
                         bg=ACCENT if main else LINE, fg="#1a1205" if main else TEXT, activebackground="#ffb560" if main else "#34496f",
                         activeforeground="#1a1205" if main else TEXT, disabledforeground="#7787a3", font=(FONT, 10, "bold" if main else "normal"))

    def picker(self, page, label, var, title):
        tk.Label(page, text=label, bg=BG, fg=TEXT, font=(FONT, 10, "bold")).pack(anchor="w")
        row = tk.Frame(page, bg=BG)
        row.pack(fill="x", pady=(4, 12))
        self.button(row, "Choose...", lambda: self.choose(var, title)).pack(side="right", padx=(8, 0))
        tk.Entry(row, textvariable=var, bg=CARD, fg=TEXT, insertbackground=TEXT, relief="flat", highlightthickness=1, highlightbackground=LINE,
                 highlightcolor=ACCENT, font=(FONT, 10)).pack(side="left", fill="x", expand=True, ipady=6)

    def choose(self, var, title):
        start = Path(var.get()) if var.get() else Path.home()
        p = filedialog.askdirectory(parent=self, title=title, initialdir=str(start if start.is_dir() else Path.home()))
        if p:
            var.set(str(Path(p) / "switch-package") if var is self.out else str(Path(p)))

    def guide(self, page, text, height=10):
        box = tk.Frame(page, bg=CARD, highlightthickness=1, highlightbackground=LINE)
        box.pack(fill="both", expand=True)
        t = tk.Text(box, bg=CARD, fg=TEXT, relief="flat", bd=0, highlightthickness=0, wrap="word", font=(FONT, 10), padx=16, pady=12, height=height,
                    spacing1=2, spacing3=3, cursor="arrow")
        bar = ttk.Scrollbar(box, command=t.yview)
        t.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        t.tag_configure("h", foreground=ACCENT, font=(FONT, 11, "bold"), spacing1=8)
        t.tag_configure("li", lmargin1=6, lmargin2=20)
        for line in text.strip().splitlines():
            if line.startswith("# "):
                t.insert("end", line[2:] + "\n", "h")
            elif line.startswith("* "):
                t.insert("end", "\u2022  " + line[2:] + "\n", "li")
            else:
                t.insert("end", line + "\n")
        t.configure(state="disabled")

    def log_box(self, page, height):
        t = tk.Text(page, bg=SIDE, fg=SOFT, relief="flat", highlightthickness=1, highlightbackground=LINE, height=height, wrap="word",
                    font=(MONO, 9), padx=10, pady=8, state="disabled")
        t.tag_configure("good", foreground=GOOD)
        t.tag_configure("bad", foreground=BAD)
        return t

    # --- pages ---
    def build_page(self, page):
        self.heading(page, "Build the package", "Makes the files for the SD card from your own copy of the game. It downloads about 270 MB and takes a few "
                     "minutes. Saved logins, chat logs and screenshots are left out.")
        self.picker(page, "Your Ephinea folder (with PsoBB.exe in it)", self.game, "Choose your Ephinea folder")
        self.picker(page, "New folder for the package (about 3 GB)", self.out, "Choose where to put the package")
        tk.Checkbutton(page, text="Use the experimental faster drawing for crowded lobbies (not tried on a Switch yet)", variable=self.merge, bg=BG, fg=SOFT,
                       selectcolor=CARD, activebackground=BG, activeforeground=TEXT, highlightthickness=0, bd=0, font=(FONT, 10)).pack(anchor="w", pady=(0, 12))
        row = tk.Frame(page, bg=BG)
        row.pack(fill="x")
        self.go = self.button(row, "Build", self.start_build, True)
        self.go.pack(side="left")
        self.stop = self.button(row, "Stop", self.stop_run)
        self.stop.pack(side="left", padx=8)
        self.stop.configure(state="disabled")
        self.next = self.button(row, "Next: install on the card", lambda: self.show("2  Install on the card"))
        self.next.pack(side="right")
        self.bar = ttk.Progressbar(page, maximum=100)
        self.bar.pack(fill="x", pady=14)
        self.build_log = self.log_box(page, 8)
        self.build_log.pack(fill="both", expand=True)

    def install_page(self, page):
        self.heading(page, "Install on the card", "Copy the package to the SD card, then let this page compare every file. The check only reads.")
        self.guide(page, INSTALL)
        tk.Frame(page, bg=BG, height=12).pack()
        self.picker(page, "SD card (the top folder, where \"switch\" and \"atmosphere\" are)", self.card, "Choose the SD card")
        row = tk.Frame(page, bg=BG)
        row.pack(fill="x", pady=(0, 10))
        self.check = self.button(row, "Check the card", self.start_check, True)
        self.check.pack(side="left")
        self.button(row, "Next: launch the game", lambda: self.show("3  Launch the game")).pack(side="right")
        self.check_log = self.log_box(page, 5)
        self.check_log.pack(fill="x")

    def launch_page(self, page):
        self.heading(page, "Launch the game", "Do these steps on the Switch. Steps 1 and 3 are only needed once.")
        self.guide(page, LAUNCH)

    def help_page(self, page):
        self.heading(page, "Help", "The most common problems and what to do.")
        self.guide(page, HELP)

    # --- work: export.py runs as its own program, so Stop can end it ---
    def say(self, box, text, tag=""):
        box.configure(state="normal")
        box.insert("end", text + "\n", tag)
        box.see("end")
        box.configure(state="disabled")

    def run(self, args, box):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.configure(state="disabled")
        self.box, self.stopping = box, False
        for b in (self.go, self.check):
            b.configure(state="disabled")
        self.stop.configure(state="normal")
        exe = Path(sys.executable)
        if exe.name.lower() == "pythonw.exe" and exe.with_name("python.exe").is_file():
            exe = exe.with_name("python.exe")
        flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
        self.proc = subprocess.Popen([str(exe), "-X", "utf8", "-u", str(HERE / "export.py"), *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, **flags)
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()

    def read(self, proc):
        text = b""
        while True:
            c = proc.stdout.read(1)
            if c in (b"\r", b"\n", b""):
                if text.strip():
                    self.lines.put(text.decode("utf-8", "replace").rstrip())
                text = b""
                if not c:
                    break
            else:
                text += c
        self.lines.put(proc.wait())

    def poll(self):
        try:
            while True:
                item = self.lines.get_nowait()
                if isinstance(item, int):
                    self.finished(item)
                    continue
                count, step = re.match(r"\s+(\d+) of (\d+)$", item), re.match(r"(\d)/4 ", item)
                if count:
                    self.bar["value"] = 15 + 60 * int(count[1]) / int(count[2])
                    continue
                if step:
                    self.bar["value"] = (3, 15, 75, 90)[int(step[1]) - 1]
                self.say(self.box, item, "bad" if re.match(r"\s*(WARNING|Missing|Download failed|Could not|Damaged)", item) else "")
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def finished(self, code):
        self.proc = None
        for b in (self.go, self.check):
            b.configure(state="normal")
        self.stop.configure(state="disabled")
        building = self.box is self.build_log
        if self.stopping:
            self.say(self.box, "Stopped. Press Build again to continue." if building else "Stopped.")
        elif code:
            self.say(self.box, "This did not finish. The reason is above." if building else "Some files are missing or different.", "bad")
        else:
            self.say(self.box, "The package is ready. Go on with page 2." if building else "The card is good. Eject it and go on with page 3.", "good")
        if building:
            self.bar["value"] = 100 if not code and not self.stopping else 0

    def stop_run(self):
        if self.proc:
            self.stopping = True
            self.proc.terminate()

    def start_build(self):
        game, out = Path(self.game.get().strip()), Path(self.out.get().strip())
        if not self.game.get().strip() or not is_game(game):
            return messagebox.showerror("No game found", "Choose the folder that contains PsoBB.exe and ephinea.dll.", parent=self)
        if not self.out.get().strip() or not out.is_absolute():
            return messagebox.showerror("No folder chosen", "Choose where to put the package.", parent=self)
        if out.exists():
            return messagebox.showerror("Folder exists", f"This folder already exists:\n{out}\n\nChoose another name. Nothing is ever overwritten.", parent=self)
        if not out.parent.is_dir():
            return messagebox.showerror("Folder missing", f"This folder does not exist:\n{out.parent}", parent=self)
        if shutil.disk_usage(out.parent).free < SPACE and not out.with_name(out.name + ".unfinished").exists():
            return messagebox.showerror("Not enough space", "The package needs about 3 GB of free space there.", parent=self)
        self.run((["--merge-draws"] if self.merge.get() else []) + [str(game), str(out)], self.build_log)

    def start_check(self):
        out, card = Path(self.out.get().strip()), Path(self.card.get().strip())
        if not self.out.get().strip() or not (out / "SHA256SUMS.txt").is_file():
            return messagebox.showerror("No package", "Build the package first, or choose the folder of a finished one on page 1.", parent=self)
        if not self.card.get().strip() or not (card / "switch").is_dir():
            return messagebox.showerror("No SD card", "Choose the top folder of the SD card. It has a folder named \"switch\" in it.", parent=self)
        self.run(["--check", str(out), str(card)], self.check_log)
        self.say(self.check_log, "Comparing about 4,100 files. This can take several minutes...")

    def close(self):
        if self.proc:
            if not messagebox.askyesno("Still working", "Stop and close? You can continue later.", parent=self):
                return
            self.stop_run()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
