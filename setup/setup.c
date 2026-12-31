/* ephinea-setup.exe: run once on the Switch, before the game. Writes the settings the game expects,
   only where they are missing, so it never replaces a login or a changed setting. /q shows no message. */
#include <windows.h>
#define PSO "Software\\SonicTeam\\PSOBB"
#define SITE "https://ephinea.pioneer2.net"
static HKEY key;
static int failed;

static void put(const char *name, DWORD type, const void *data, DWORD size)
{
    if (RegQueryValueExA(key, name, 0, 0, 0, 0) == ERROR_FILE_NOT_FOUND
        && RegSetValueExA(key, name, 0, type, data, size)) failed = 1;
}
static void num(const char *name, DWORD v) { put(name, REG_DWORD, &v, 4); }
static void str(const char *name, const char *v) { put(name, REG_SZ, v, lstrlenA(v) + 1); }
#define BIN(name, ...) do { static const BYTE b[] = {__VA_ARGS__}; put(name, REG_BINARY, b, sizeof b); } while (0)

static void open_key(const char *path)
{
    if (RegCreateKeyExA(HKEY_CURRENT_USER, path, 0, 0, 0, KEY_READ | KEY_WRITE, 0, &key, 0)) failed = 1;
}

void start(void)
{
    static const struct { const char *name; DWORD v; } eph[] = {
        {"USE_D3D9", 1}, {"NEW_RES_WIDTH", 1280}, {"NEW_RES_HEIGHT", 720}, {"CLASSIC_FULLSCREEN", 0},
        {"MSAA_QUALITY", 0}, {"AF_QUALITY", 0}, {"BGM_LEVEL", 6}, {"SFX_LEVEL", 6}, {"LANG", 0}, {"IME", 0},
        {"HUD_SCALE", 100}, {"DAMAGE_SCALE", 100}, {"PRIMITIVE_SCALE", 100}, {"RARE_DROP_SFX", 1},
        {"CHARACTER_BANK", 1}, {"LARGE_BANK_WINDOW", 1}, {"QUICK_MENU_MATERIALS", 1},
        {"QUICK_MENU_UNTEKKED_WEAPONS", 1}, {"OPM_INVULNERABILITY", 1}, {"BLINKING_SDJZ", 1},
        {"MAG_ALERT_TIME", 30}, {"MENU_SCROLL_REPEAT_DELAY", 6}, {"MENU_SCROLL_REPEAT_INTERVAL", 5},
        {"CAMERA_SENSITIVITY", 5}, {"CAMERA_DEADZONE", 10}, {"USE_XINPUT", 0} /* needs Windows 8 */, {"XINPUT_DEADZONE_RADIUS", 10},
        {"XINPUT_AXIS_SNAPPING", 10}, {"XINPUT_TRIGGER_PRESS", 10}, {"INDTEX_SCALE_TELEPIPE", 100},
        {"INDTEX_SCALE_ENV", 100}, {"INDTEX_SCALE_PARTICLE", 100}};
    const char *c = GetCommandLineA();
    int i, quiet = 0;
    for (; *c; c++) if (c[0] == '/' && c[1] == 'q') quiet = 1;
    open_key(PSO);
    if (!failed) {
        str("ACCOUNT", ""); str("PASSWORD", ""); num("ACCOUNT_CHECK", 1);
        BIN("ACCOUNT_CTRL", 0x3d, 0xaa, 0xd0, 0x6e, 0xae, 0x64, 0xcd, 0x48);
        str("BILLING_SITE", SITE); str("OFFICIAL_SITE", SITE); num("CLIENT_CODE", 14);
        BIN("CTRLBUF", 2,0,0,0, 1,0,0,0, 0,0,0,0);
        num("EXT0", 2); num("FOCUS_SOUND", 1); str("FONT_JPN", "Tahoma");
        /* custom: everything low, view distance in the middle, automatic frame skip */
        BIN("GRAPHICCTRL", 3,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0xff,0xff);
        num("INSTALL", 1); num("OldCheck", 1); num("WINDOW_MODE", 0); num("WORD_WRAP", 1);
        BIN("SOUNDCTRL", 1,0,0,0, 1,0,0,0, 1,0,0,0);
        RegCloseKey(key);
        open_key(PSO "\\Ephinea");
        for (i = 0; !failed && i < (int)(sizeof eph / sizeof *eph); i++) num(eph[i].name, eph[i].v);
    }
    if (!failed) {                      /* the game does not start in Wine's default Windows 10 mode */
        RegCloseKey(key);
        open_key("Software\\Wine\\AppDefaults\\PsoBB.exe");
        if (!failed) str("Version", "win7");
    }
    if (!quiet) MessageBoxA(0, failed ? "The settings could not be saved." : "Ready. Now start PsoBB.exe.",
                            "Unofficial Switch setup", failed ? MB_ICONERROR : MB_OK);
    ExitProcess(failed);
}
