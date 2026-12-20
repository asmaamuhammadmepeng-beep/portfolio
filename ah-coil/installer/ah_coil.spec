# PyInstaller spec for AH Coil.  Build from the ah-coil folder:
#   pyinstaller --noconfirm installer/ah_coil.spec
import sys
from pathlib import Path

root = Path(SPECPATH).parent
icon = str(root / "ah_coil" / "assets" / "logo.ico")

a = Analysis(
    [str(root / "installer" / "launch.py")],
    pathex=[str(root)],
    datas=[(str(root / "ah_coil" / "assets"), "ah_coil/assets")],
    hiddenimports=["matplotlib.backends.backend_qtagg", "openpyxl"],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtQml", "PySide6.QtQuick",
              "PySide6.Qt3DCore", "PySide6.QtMultimedia", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="AH Coil",
    console=False,
    icon=icon,
    version=str(root / "installer" / "version_info.txt") if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="AH Coil")
