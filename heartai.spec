# ============================================================
# heartai.spec — PyInstaller build specification
# Updated for PostgreSQL (Supabase) version
# ============================================================

import sys, os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

added_files = [
    ("templates",        "templates"),
    ("heart_model.pkl",  "."),
    ("scaler.pkl",       "."),
    ("heartai.ico",      "."),
]

if os.path.exists("resnet_ecg_model.pth"):
    added_files.append(("resnet_ecg_model.pth", "."))

added_files += collect_data_files("torchvision")
added_files += collect_data_files("sklearn")

hidden = [
    "flask", "flask.templating", "jinja2", "jinja2.ext",
    "werkzeug", "werkzeug.serving", "werkzeug.debug", "click",
    "webview", "webview.platforms.winforms",
    "webview.platforms.gtk", "webview.platforms.cocoa",
    "psycopg2", "psycopg2.extras", "dotenv",
    "pandas", "sklearn", "sklearn.ensemble", "sklearn.preprocessing",
    "joblib", "scipy", "scipy.sparse", "scipy.special",
    "scipy.special._cdflib",
    "torch", "torchvision", "torchvision.models",
    "torchvision.transforms", "PIL", "PIL.Image",
    "hashlib", "socket", "threading",
    "app", "database", "report",
]

hidden += collect_submodules("sklearn")
hidden += collect_submodules("psycopg2")

a = Analysis(
    ["run.py"],
    pathex=["."],
    binaries=[],
    datas=added_files,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "tkinter", "PyQt5", "PyQt6",
              "IPython", "notebook", "pytest", "sqlite3"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, a.binaries, a.zipfiles, a.datas, [],
    name="HeartAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="heartai.ico",
    onefile=True,
)
