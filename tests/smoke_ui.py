import os,tempfile,json
os.environ["QT_QPA_PLATFORM"]="windows"
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from quiron.app import App
from quiron.core import Lab,fixture_answer
app=QApplication([])
with tempfile.TemporaryDirectory() as d:
    lab=Lab(Path(d)/"fixture.sqlite");w=App(lab);w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();app.processEvents()
    assert w.tabs.count()==3
    w.consent.setChecked(True);w.create();w.plan();assert "Avaliação inicial" in w.objective.toPlainText()
    w.comp.setCurrentIndex(1);w.plan();assert "pré" in w.objective.toPlainText().lower() or "prerequisite" in w.objective.toPlainText();w.prereq()
    for i in range(4):
        w.issue();t=w.ticket;a=fixture_answer(lab.path,t["id"]);w.response.setText(str(a+(1 if i==1 else 0)));w.answer()
    w.issue();t=w.ticket;assert t["role"]=="transfer";w.response.setText(str(fixture_answer(lab.path,t["id"])));w.answer()
    w.review();assert w.day.text()=="2026-01-02"
    w.issue();t=w.ticket;assert t["role"]=="retention";w.response.setText(str(fixture_answer(lab.path,t["id"])));w.answer()
    assert lab.status(w.profile)[0]["labCriterion"]
    result=w.compare_policies();assert not result["efficacyClaim"]
    out=Path("provas");out.mkdir(exist_ok=True)
    w.tabs.setCurrentIndex(0);w.plan();app.processEvents();assert w.grab().save(str(out/"P25-T01-SMOKE.png"))
    w.issue();w.hint();app.processEvents();assert w.grab().save(str(out/"P25-T02-SMOKE.png"))
    w.tabs.setCurrentIndex(2);w.refresh();app.processEvents();assert w.grab().save(str(out/"P25-T03-SMOKE.png"))
    (out/"SMOKE-UI.json").write_text(json.dumps({"backend":"Qt Windows hidden","screens":3,"scenario":{"baseline":True,"incorrectRemediation":True,"prerequisite":True,"holdoutTransfer":True,"retention":True,"distinctPolicies":True},"aggregate":lab.aggregate(w.profile),"comparison":result,"note":"Dados fictícios. Sem eficácia alegada."},ensure_ascii=False,indent=2),encoding="utf-8")
    w.close()
print("UI P25 3/3: pré-requisito, erro, tarefa inédita, retenção, comparação e capturas reais")


