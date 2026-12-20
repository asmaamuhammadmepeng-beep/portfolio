import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from openpyxl import load_workbook  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from ah_coil.engine import DEFAULTS, calculate  # noqa: E402
from ah_coil.reports import export_excel, export_pdf  # noqa: E402

app = QApplication.instance() or QApplication([])


def test_pdf_and_excel(tmp_path):
    r = calculate({**DEFAULTS, "coilType": "dx"})
    pdf = tmp_path / "r.pdf"
    export_pdf(str(pdf), r, "SI", "Test")
    assert pdf.read_bytes()[:4] == b"%PDF" and pdf.stat().st_size > 50_000  # chart image embedded
    xl = tmp_path / "r.xlsx"
    export_excel(str(xl), r, "IP", "Test")
    wb = load_workbook(xl)
    assert wb.sheetnames == ["Summary", "Psychrometric chart", "State points", "Load breakdown", "Checks"]
    assert len(wb["Psychrometric chart"]._images) == 1
