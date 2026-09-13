# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Mosaic Editor (ТЗ 1.4, 8.5).

Build a FOLDER bundle (no --onefile): the distribution directory contains
mosaic_editor.exe, Qt DLLs, and the resources (icon, icons/, palettes/).
The patterns/ library folder is created next to the exe on first run.

Usage (from the repository root):
    pyinstaller build/mosaic_editor.spec --noconfirm
Result: dist/MosaicEditor/MosaicEditor.exe
"""
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "mosaic_editor")

block_cipher = None

a = Analysis(
    [os.path.join(ROOT, "run.py")],
    pathex=[ROOT],
    binaries=[],
    datas=[
        # (source, destination inside the bundle) -- resources must land
        # next to the code so mosaic_editor/resources/... resolves both
        # in dev (source tree) and frozen (_MEIPASS/mosaic_editor/...)
        (os.path.join(SRC, "resources"), os.path.join("mosaic_editor", "resources")),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy", "pandas"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MosaicEditor",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,                       # windowed app (ТЗ 8.5)
    icon=os.path.join(SRC, "resources", "icon.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name="MosaicEditor",                 # distribution folder name
)
