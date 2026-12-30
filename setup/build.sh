#!/bin/sh
# Builds ephinea-setup.exe (32-bit; needs clang, lld, llvm).
cd "$(dirname "$0")" && set -e
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
lib() { n=$1; shift; { echo "LIBRARY $n.dll"; echo EXPORTS; printf '%s\n' "$@"; } > "$T/$n.def"
        llvm-dlltool -m i386 -k -d "$T/$n.def" -l "$T/$n.lib"; }
lib KERNEL32 ExitProcess@4 GetCommandLineA@0 lstrlenA@4
lib USER32 MessageBoxA@16
lib ADVAPI32 RegCreateKeyExA@36 RegQueryValueExA@24 RegSetValueExA@24 RegCloseKey@4
cat > "$T/windows.h" <<'H'
typedef unsigned long DWORD; typedef unsigned char BYTE; typedef void *HKEY;
#define W(t) __declspec(dllimport) t __stdcall
W(void) ExitProcess(unsigned); W(char *) GetCommandLineA(void); W(int) lstrlenA(const char *);
W(int) MessageBoxA(void *, const char *, const char *, unsigned);
W(long) RegCreateKeyExA(HKEY, const char *, DWORD, char *, DWORD, DWORD, void *, HKEY *, DWORD *);
W(long) RegQueryValueExA(HKEY, const char *, DWORD *, DWORD *, BYTE *, DWORD *);
W(long) RegSetValueExA(HKEY, const char *, DWORD, DWORD, const void *, DWORD);
W(long) RegCloseKey(HKEY);
#define HKEY_CURRENT_USER ((HKEY)0x80000001)
#define KEY_READ 0x20019
#define KEY_WRITE 0x20006
#define REG_SZ 1
#define REG_BINARY 3
#define REG_DWORD 4
#define ERROR_FILE_NOT_FOUND 2
#define MB_OK 0
#define MB_ICONERROR 16
H
clang --target=i686-pc-windows-msvc -isystem "$T" -O1 -ffreestanding -fno-builtin -fno-stack-protector -Wall -c setup.c -o "$T/s.obj"
lld-link /nologo /machine:x86 /nodefaultlib /entry:start /subsystem:windows /safeseh:no /out:ephinea-setup.exe \
    "$T/s.obj" "$T/KERNEL32.lib" "$T/USER32.lib" "$T/ADVAPI32.lib"
