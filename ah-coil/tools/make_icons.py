"""Render the AH Coil badge to PNG and ICO files in ah_coil/assets."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QGuiApplication  # noqa: E402
from PIL import Image  # noqa: E402

from ah_coil.logo import logo_pixmap  # noqa: E402

app = QGuiApplication(sys.argv)
out = ROOT / "ah_coil" / "assets"
out.mkdir(parents=True, exist_ok=True)
logo_pixmap(1024).save(str(out / "logo.png"))
logo_pixmap(256).save(str(out / "logo-256.png"))
img = Image.open(out / "logo.png")
img.save(out / "logo.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icons written to", out)
