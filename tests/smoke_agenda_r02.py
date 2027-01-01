import os,tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PyQt6.QtWidgets import QApplication
from quiron.app import App
from quiron.core import Lab,fixture_answer
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    lab=Lab(Path(d)/"fixture.sqlite");w=App(lab);w.consent.setChecked(True);w.create()
    a=w.show_agenda();assert a["recommendation"] is None
    for _ in range(4):
        w.issue();w.response.setText(str(fixture_answer(lab.path,w.ticket["id"])));w.answer()
    before=lab.path.read_bytes();a=w.show_agenda()
    assert a["recommendation"]["day"]=="2026-01-02"
    assert w.day.text()=="2026-01-01" and before==lab.path.read_bytes()
    w.select_agenda();assert w.day.text()=="2026-01-02" and before==lab.path.read_bytes()
    w.issue();assert w.ticket["role"]=="retention"
    w.day.setText("2026-01-10");a=w.show_agenda();assert a["recommendation"]["action"]=="resume"
    w.select_agenda();assert w.day.text()=="2026-01-02"
    w.response.setText(str(fixture_answer(lab.path,w.ticket["id"])));w.answer()
    assert w.show_agenda()["recommendation"]["day"]=="2026-01-05"
    w.close()
print("GUI: 8 verificacoes reais; agenda sem mutacao, escolha explicita, retomada e reagendamento")
