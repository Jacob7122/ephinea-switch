#!/usr/bin/env python3
"""Builds the Switch package for Ephinea PSOBB from your own copy of the game.

    python export.py GAME_FOLDER OUTPUT_FOLDER                  build the package
    python export.py --merge-draws GAME_FOLDER OUTPUT_FOLDER    the same with the experimental DXVK
    python export.py --check OUTPUT_FOLDER CARD                 compare the SD card with the package

Needs Python 3.8 or newer, nothing else. Contains no game files: they are copied from GAME_FOLDER.
"""
import concurrent.futures as cf, hashlib, http.client, io, json, re, shutil, sys, time, urllib.request, zipfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORKDECK = ("https://github.com/plv890/CorkDeck/releases/download/v0.6/CorkDeck-0.6.zip",
            "c520573ff016cca518d5acee2e6d07fbcd0da6e34c65d6e911768ed84edb55ff")
# Built from the patches in corkdeck/ and dxvk/, too large to keep beside them
RELEASE = "https://github.com/Jacob7122/ephinea-switch/releases/download/v1.0/"
RUNTIME = (RELEASE + "wine-nx-runtime.nro", "fe6370b5acbc93616e2517b382a4f33bc17bf769fbdd2f36bf16ce11c6a48f0d")
MERGE = (RELEASE + "d3d9-merge.dll", "a360f524fe67f9de7237bacdadbca17a039e519f4b3c0ac4734e313080bc703b")
MERGE_CONF = "d3d9.mergeDraws = True\nd3d9.skipRedundantState = True\nd3d9.drawStats = 300\n"
DINPUT_SHA = "55dd28e0706c134c8ffa229a01faf10247c02c43eea5ccfd7ec00e214aeba73e"
# The set of Windows components CorkDeck 0.6 itself installs (source/horizon_dlls.h)
RAW = "https://raw.githubusercontent.com/autorunhq/autorun-horizon-dlls/"
REV = RAW + "5d6eccb82c266f037dd4305037c986b6303cd59a/"
MANIFEST = (REV + "switch/wine/horizon-dlls/manifest.json", "e3b0bde819dfb25008b8f6e2675de6cfb71784dc2ccf67a64e9a861ff0711bb6")
FOLDERS = ["drive_c/windows/system32", "drive_c/windows/syswow64", "drive_c/dxvk", "drive_c/dxvk64", "drive_c/vkd3d64"] + \
          ["drive_c/physx/Engine/v" + v for v in "2.7.1 2.7.3 2.7.4 2.7.5 2.7.6 2.8.0 2.8.1 2.8.3".split()]
FEATURES = set("""iface:crypt32.dll:b64074e5ddc8 iface:ntdll.dll:882b3e3a314b iface:opengl32.dll:8ccacd56f03e iface:win32u.dll:3feb44be32f5 iface:winebox64.dll:6afa9e57e94f iface:winenxaudio.drv:385bb733900f iface:winevulkan.dll:93d32556c5cb iface:wmadmod.dll:ced86b7c8a65 iface:ws2_32.dll:09d3f0016a46 iface:xinput1_1.dll:a02ed9c6c7b5 iface:xinput1_2.dll:a02ed9c6c7b5 iface:xinput1_3.dll:a02ed9c6c7b5 iface:xinput1_4.dll:a02ed9c6c7b5 unixlib32:crypt32.dll unixlib32:dinput.dll unixlib32:dinput8.dll unixlib32:dnsapi.dll unixlib32:opengl32.dll unixlib32:winenxaudio.drv unixlib32:winevulkan.dll unixlib32:wmadmod.dll unixlib32:ws2_32.dll unixlib32:xinput1_1.dll unixlib32:xinput1_2.dll unixlib32:xinput1_3.dll unixlib32:xinput1_4.dll unixlib:crypt32.dll unixlib:dinput.dll unixlib:dinput8.dll unixlib:dnsapi.dll unixlib:libarm64ecfex.dll unixlib:libwow64fex.dll unixlib:opengl32.dll unixlib:win32u.dll unixlib:winebox64.dll unixlib:winebox64ec.dll unixlib:winenxaudio.drv unixlib:winevulkan.dll unixlib:wmadmod.dll unixlib:ws2_32.dll unixlib:xinput1_3.dll unixlib:xinput1_4.dll""".split())
FEX_SHA = "85da2e24694ccc987be5b6d72e7ce6b62da6a826dad4402b1852922f743f1a29"
# Only these are copied. Saved logins, chat logs and screenshots stay where they are.
GAME = ["PsoBB.exe", "ephinea.dll", "D3DCompiler_43.dll", "d3dx9_43.dll", "PSO.ini", "advanced_config.txt",
        "effectparams.txt", "reticle.txt", "data", "font", "dxdg"]
SETTINGS = """title=Ephinea PSOBB (unofficial setup)
dxvk-hud=fps
FEX_SMCCHECKS=mtrack
FEX_X87REDUCEDPRECISION=1
four-cores=1
vsync=0
dinput-gamepad=legacy
button-layout=xbox
mouse-cursor=hide
lsfg-performance=0
directx10=0
cpu=fex
sync=standard
own-controls=1
pad-as-keyboard=0
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(url, digest):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ephinea-switch-exporter"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if hashlib.sha256(data).hexdigest() == digest.lower():
                return data
            problem = "wrong checksum"
        except (OSError, http.client.HTTPException) as e:
            problem = e
        time.sleep(2 * attempt + 1)
    raise SystemExit(f"Download failed: {url}\n{problem}")


def component(root, f):
    """One Windows component, downloaded compressed when the repository has it that way."""
    to, packed = root / f["path"] / f["name"], f.get("compressed")
    if to.is_file() and to.stat().st_size == f["size"] and sha(to) == f["sha256"].lower():
        return
    src = packed or f
    data = fetch(src["url"].replace(RAW + "main/", REV, 1), src["sha256"])
    if packed:
        data = zlib.decompress(data)
    if len(data) != f["size"] or hashlib.sha256(data).hexdigest() != f["sha256"].lower():
        raise SystemExit("Damaged component: " + f["name"])
    to.parent.mkdir(parents=True, exist_ok=True)
    part = to.with_name(to.name + ".part")
    part.write_bytes(data)
    part.replace(to)


def js(text):
    out = "".join("\\" + c if c in '"\\' else "\\u%04x" % ord(c) if ord(c) < 32 else c for c in text)
    return '"' + out + '"'


def write_record(root, m, files):
    """The two files CorkDeck writes after installing components, in its own format."""
    out = ['{"schema":2,"flavor":"arm64x","source":{"commit":%s,"wine":%s},"categories":{%s},"files":[' % (
        js(m["source"]["commit"]), js(m["source"]["wine"]),
        ",".join(js(k) + ":" + js(v) for k, v in m["categories"].items()))]
    rows, reg, claimed = [], [], set()
    for f in files:
        rows.append('\n{"name":%s,"path":%s,"arch":%s,"category":%s,"version":%d,"size":%d,"sha256":"%s","url":%s,'
                    '"requires":{"flavor":"arm64x","features":[%s]},"classes":[%s]}' % (
                        js(f["name"]), js(f["path"]), js(f["arch"]), js(f.get("category") or "system"), f["version"], f["size"],
                        f["sha256"].lower(), js(f["url"]), ",".join(map(js, f["requires"].get("features", []))),
                        ",".join('{"clsid":"%s","name":%s,"threading":"%s"}' % (c["clsid"], js(c["name"]), c["threading"])
                                 for c in f.get("classes", []))))
    for wanted32 in (True, False):
        for f in files:
            if (f["arch"] == "i386") != wanted32:
                continue
            for c in f.get("classes", []):
                if c["clsid"].lower() in claimed:
                    continue
                claimed.add(c["clsid"].lower())
                reg.append(';; %s: %s\n[Software\\\\Classes\\\\CLSID\\\\{%s}\\\\InprocServer32]\n@="%s"\n"ThreadingModel"="%s"\n\n' % (
                    f["name"].rpartition(".")[0], c["name"], c["clsid"], f["name"], c["threading"]))
    d = root / "horizon-dlls"
    d.mkdir(exist_ok=True)
    (d / "manifest.json").write_bytes((out[0] + ",".join(rows) + "\n]}\n").encode())
    (d / "classes.reg").write_bytes(("WINE REGISTRY Version 2\n;; The COM classes the DLLs on this card serve, "
                                     "from their manifest.\n\n" + "".join(reg)).encode())


def build(game, out, merge=False):
    if not (game / "PsoBB.exe").is_file() or not (game / "ephinea.dll").is_file():
        raise SystemExit(f"No Ephinea game in: {game}\nChoose the folder that contains PsoBB.exe and ephinea.dll.")
    if out.exists():
        raise SystemExit("Choose an output folder that does not exist yet.")
    if game.resolve() in out.resolve().parents:
        raise SystemExit("The output folder must not be inside the game folder.")
    fex = HERE / "fex/libwow64fex.dll"
    if sha(fex) != FEX_SHA:
        raise SystemExit("fex/libwow64fex.dll is damaged. Download this project again.")
    dinput = HERE / "corkdeck/dinput8.dll"
    if sha(dinput) != DINPUT_SHA:
        raise SystemExit("corkdeck/dinput8.dll is damaged. Download this project again.")
    tmp = out.with_name(out.name + ".unfinished")          # an interrupted run continues here
    root = tmp / "switch/wine"
    root.mkdir(parents=True, exist_ok=True)

    print("1/4 CorkDeck 0.6 and the changed version of it (about 70 MB)")
    cork = zipfile.ZipFile(io.BytesIO(fetch(*CORKDECK)))
    runtime = fetch(*RUNTIME)
    d3d9 = fetch(*MERGE) if merge else None
    print("2/4 Windows components (about 200 MB to download)")
    m = json.loads(fetch(*MANIFEST))
    files = [f for f in m["files"] if f["path"] in FOLDERS and set(f["requires"].get("features", [])) <= FEATURES]
    for f in files:
        if not re.fullmatch(r"[A-Za-z0-9_+-][A-Za-z0-9._+-]*", f["name"]) or not f["url"].startswith(RAW):
            raise SystemExit("Unexpected entry in the component list: " + f["name"])
    with cf.ThreadPoolExecutor(8) as pool:
        jobs = [pool.submit(component, root, f) for f in files]
        try:
            for n, job in enumerate(cf.as_completed(jobs), 1):
                job.result()
                if n % 50 == 0 or n == len(jobs):
                    print(f"\r    {n} of {len(jobs)}", end="", flush=True)
        except BaseException:
            for job in jobs:
                job.cancel()
            raise
    print()
    write_record(root, m, files)
    # CorkDeck's own files go last: its dinput8.dll has the controller support
    for i in cork.infolist():
        p = i.filename.split("/")
        if p[0] != "switch" or i.is_dir() or ".." in p or (p[2:3] == ["drive_c"] and p[3] != "windows"):
            continue                                       # the rest are helpers for other games
        to = tmp.joinpath(*p)
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(cork.read(i))
    shutil.copyfile(fex, root / "drive_c/windows/system32/libwow64fex.dll")
    shutil.copyfile(dinput, root / "drive_c/windows/syswow64/dinput8.dll")
    (root / "wine-nx-runtime.nro").write_bytes(runtime)
    if merge:
        dxvk = root / "drive_c/dxvk/d3d9.dll"
        dxvk.with_name("d3d9-original.bin").write_bytes(dxvk.read_bytes())
        dxvk.write_bytes(d3d9)
        (root / "dxvk-experiment.conf").write_bytes(MERGE_CONF.encode())

    print("3/4 Your game files")
    to = root / "drive_c/EphineaPSO"
    if to.exists():
        shutil.rmtree(to)
    for d in ("log", "bmp", "teamflag"):
        (to / d).mkdir(parents=True)
    for name in GAME:
        src = game / name
        if src.is_dir():
            shutil.copytree(src, to / name, copy_function=shutil.copyfile)
            missing = not any((to / name).iterdir())
        elif src.is_file():
            shutil.copyfile(src, to / name)
            missing = False
        else:
            missing = True
        if missing:
            print("    WARNING, missing or empty in the game folder:", name)
    shutil.copyfile(HERE / "setup/ephinea-setup.exe", to / "ephinea-setup.exe")
    (to / "PsoBB.wine-nx.txt").write_bytes(SETTINGS.encode())

    print("4/4 Checksums")
    names = sorted(p for p in (tmp / "switch").rglob("*") if p.is_file())
    with cf.ThreadPoolExecutor(8) as pool:
        sums = list(pool.map(sha, names))
    with open(tmp / "SHA256SUMS.txt", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{s}  {p.relative_to(tmp).as_posix()}\n" for s, p in zip(sums, names))
    size = sum(p.stat().st_size for p in names) / 1e9
    tmp.rename(out)
    print(f"\nDone: {out} ({size:.1f} GB)\nCopy the 'switch' folder in it to the root of the SD card and merge it with the one there.\n"
          "It contains your copy of the game: do not share it.")


def check(out, card):
    bad = n = 0
    for line in open(out / "SHA256SUMS.txt", encoding="utf-8"):
        digest, name = line.rstrip("\n").split("  ", 1)
        n += 1
        p = card / name
        if not p.is_file() or sha(p) != digest:
            bad += 1
            print("Missing or different:", name)
    print(f"{n - bad} of {n} files on the card match." + (" Copy the others again." if bad else ""))
    return bool(bad)


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if len(a) == 3 and a[0] == "--check":
            sys.exit(check(Path(a[1]), Path(a[2])))
        merge = a[:1] == ["--merge-draws"]
        a = a[merge:]
        if len(a) != 2 or a[0].startswith("-"):
            sys.exit(__doc__)
        build(Path(a[0]), Path(a[1]), merge)
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again to continue.")
    except OSError as e:
        sys.exit(f"\nCould not finish: {e}")
