from PyInstaller.utils.hooks import collect_all
mp_datas, mp_binaries, mp_hiddenimports = collect_all('mediapipe')

# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src/main.py'],
    pathex=[],
    binaries=mp_binaries,
    datas=mp_datas + [('models/face_landmarker.task', 'models')],
    hiddenimports=mp_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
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
    name='TrackIt',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='TrackIt',
)
app = BUNDLE(
    coll,
    name='TrackIt.app',
    icon='assets/icon.ico',
    bundle_identifier=None,
    info_plist={
        'NSCameraUsageDescription': 'TrackIt uses your camera to track your head movement.',
    },
)
