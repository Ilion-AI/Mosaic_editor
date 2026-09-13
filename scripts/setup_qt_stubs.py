#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build stub .so libraries for headless (offscreen) Qt testing on bare
Linux CI sandboxes without OpenGL/X11/DBus (see tests/conftest.py).

The stubs satisfy the dynamic linker so PyQt6 can import and run with
QT_QPA_PLATFORM=offscreen.  Real GL calls are never made offscreen.

Usage:  python scripts/setup_qt_stubs.py [target_dir] [venv_dir]
Default target: /home/user/.qt-stubs
"""
import glob
import json
import os
import subprocess
import sys

PREFIXES = {"libGL.so.1": ("gl",),
            "libEGL.so.1": ("egl",),
            "libxkbcommon.so.0": ("xkb",),
            "libdbus-1.so.3": ("dbus",)}
VERSION_TAGS = {"libxkbcommon.so.0": "V_0.5.0",
                "libdbus-1.so.3": "LIBDBUS_1_3"}


def undef_syms(path):
    out = subprocess.run(["readelf", "-Ws", path],
                         capture_output=True, text=True).stdout
    syms = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 8 and parts[6] == "UND":
            syms.add(parts[7].split("@")[0])
    return syms


def main():
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "/home/user/.qt-stubs"
    venv = sys.argv[2] if len(sys.argv) > 2 else ".venv"
    qt_libs = glob.glob(os.path.join(
        venv, "lib/python3.*/site-packages/PyQt6/Qt6/lib/libQt6*.so*"))
    platform_plugins = glob.glob(os.path.join(
        venv, "lib/python3.*/site-packages/PyQt6/Qt6/plugins/platforms/*.so"))
    libs = qt_libs + platform_plugins
    if not libs:
        print("PyQt6 not found in", venv)
        return 1
    want = {t: {} for t in PREFIXES}
    for lib in libs:
        for sym in undef_syms(lib):
            for target, prefixes in PREFIXES.items():
                if sym.startswith(tuple(prefixes)):
                    # versioned symbol names arrive as sym@VER in raw
                    # readelf output; undef_syms strips after '@'
                    want[target].setdefault(None, set()).add(sym)
    os.makedirs(target_dir, exist_ok=True)
    for target, vers in want.items():
        syms = sorted(set().union(*vers.values()))
        cpath = os.path.join(target_dir, target + ".c")
        with open(cpath, "w") as f:
            f.write("/* generated stub for headless Qt testing */\n")
            for s in syms:
                f.write("void *%s(void) { return 0; }\n" % s)
        cmd = ["gcc", "-shared", "-fPIC", "-O0", "-o",
               os.path.join(target_dir, target), cpath,
               "-Wl,-soname," + target]
        if target in VERSION_TAGS:
            vfile = os.path.join(target_dir, target + ".ver")
            with open(vfile, "w") as f:
                f.write("%s { global: %s; };\n"
                        % (VERSION_TAGS[target], "; ".join(syms)))
            cmd.append("-Wl,--version-script=" + vfile)
        subprocess.run(cmd, check=True)
        print("built", target, "(%d symbols)" % len(syms))
    print("stub dir:", target_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
