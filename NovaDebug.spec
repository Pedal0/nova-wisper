# -*- mode: python ; coding: utf-8 -*-
# Debug build: same as Nova.spec but with a visible console window.
# Use: uv run --extra cohere --extra meetings --extra dev python scripts/build.py --debug
from PyInstaller.utils.hooks import collect_all

datas = [('config.yaml', '.')]
binaries = []
hiddenimports = ['wisper.ui.tk.overlay.overlay_hud.overlay_hud']
tmp_ret = collect_all('sherpa_onnx')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pyaudiowpatch')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('av')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['src\\wisper\\app.py'],
    pathex=['src'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=['hooks'],
    hooksconfig={},
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='NovaDebug',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets\\nova.ico'],
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='NovaDebug')
