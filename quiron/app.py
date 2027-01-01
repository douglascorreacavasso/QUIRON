import sys,tempfile,json,os
from datetime import date,timedelta
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon,QFont,QFontDatabase
from PyQt6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QCheckBox,QTabWidget,QLineEdit,QListWidget,QTextEdit,QMessageBox,QFileDialog)
from .core import Lab,COMP,compare_synthetic
BASE=Path(__file__).resolve().parents[1]
LABELS={"resume":"Retomar tarefa pendente","baseline":"Avaliação inicial","train":"Treino","retention":"Retenção","transfer":"Transferência","prerequisite":"Pré-requisito","assessment":"Avaliação sem auxílio","worked":"Exemplo resolvido","practice":"Prática","explanation":"Explicação","recall":"Recuperação sem dicas","adaptive":"adaptativa","fixed":"fixa"}
def label(x):return LABELS.get(x,x)
STYLE="""QWidget{background:#091824;color:#e8f5fa;font-family:'Segoe UI';font-size:14px} QTabWidget::pane{border:1px solid #345566;border-radius:12px;background:#102431} QTabBar::tab{background:#122b38;padding:12px 22px;border:1px solid #345566;border-radius:10px} QTabBar::tab:selected{color:#49d7ed;border-color:#49d7ed} QPushButton{background:#173d49;border:1px solid #49d7ed;border-radius:8px;padding:9px;color:#e8f5fa} QPushButton:hover{background:#1c5262} QLineEdit,QTextEdit,QListWidget,QComboBox{background:#102431;border:1px solid #345566;border-radius:8px;padding:8px} QLabel#heading{color:#49d7ed;font-size:28px;font-weight:700} QLabel#status{color:#9edbea} QLabel#prompt{font-size:20px;color:#d5fbff}"""
def init_font():
    for n in ("segoeui.ttf","segoeuib.ttf"):
        f=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
        if f.is_file():QFontDatabase.addApplicationFont(str(f))
    QApplication.instance().setFont(QFont("Segoe UI",10))
class DragLabel(QLabel):
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.window().windowHandle():self.window().windowHandle().startSystemMove()
class App(QMainWindow):
    def __init__(self,lab):
        super().__init__();init_font();self.lab=lab;self.profile=None;self.ticket=None
        self.setWindowTitle("QUÍRON • Laboratório de aprendizagem");self.setWindowIcon(QIcon(str(BASE/"assets/P25-ICON.png")));self.setWindowFlags(Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint);self.resize(1100,720);self.setStyleSheet(STYLE)
        central=QWidget();central.setObjectName("shell");central.setStyleSheet("QWidget#shell{border:1px solid #345566;border-radius:18px}");self.setCentralWidget(central);v=QVBoxLayout(central)
        row=QHBoxLayout();h=DragLabel("QUÍRON");h.setObjectName("heading");row.addWidget(h);row.addWidget(QLabel("Laboratório adaptativo · somente perfis fictícios"));row.addStretch()
        for label,func in [("—",self.showMinimized),("□",lambda:self.showNormal() if self.isMaximized() else self.showMaximized()),("×",self.close)]:
            b=QPushButton(label);b.setFixedWidth(42);b.clicked.connect(func);row.addWidget(b)
        v.addLayout(row);self.tabs=QTabWidget();v.addWidget(self.tabs,1);self.status=QLabel("Crie um perfil de laboratório fictício.");self.status.setObjectName("status");v.addWidget(self.status);self.setup();self.reload_profiles()
    def button(self,label,fn,lay):
        b=QPushButton(label);b.clicked.connect(lambda checked=False:self.guard(fn));lay.addWidget(b);return b
    def guard(self,fn):
        try:fn()
        except Exception as e:self.status.setText("Atenção: "+str(e))
    def setup(self):
        w=QWidget();v=QVBoxLayout(w);v.addWidget(QLabel("Escopo: exercícios sintéticos de aritmética, não avaliação psicológica, escolar ou clínica."))
        f=QFormLayout();self.policy=QComboBox();self.policy.addItem("Adaptativa", "adaptive");self.policy.addItem("Sequência fixa (controle)","fixed");self.consent=QCheckBox("Confirmo: perfil totalmente fictício, sem dados de pessoa real.");f.addRow("Política",self.policy);f.addRow("Consentimento",self.consent);v.addLayout(f);self.button("Criar perfil fictício",self.create,v)
        self.profiles=QComboBox();v.addWidget(self.profiles);row=QHBoxLayout();self.button("Abrir perfil",self.open,row);self.button("Revogar consentimento",self.revoke,row);v.addLayout(row)
        form=QFormLayout();self.comp=QComboBox()
        for k,c in COMP.items():self.comp.addItem(c["title"],k)
        self.day=QLineEdit("2026-01-01");form.addRow("Competência",self.comp);form.addRow("Data simulada AAAA-MM-DD",self.day);v.addLayout(form)
        self.objective=QTextEdit();self.objective.setReadOnly(True);v.addWidget(self.objective,1);row=QHBoxLayout();self.button("Selecionar estratégia / avaliar lacuna",self.plan,row);self.button("Abrir pré-requisito",self.prereq,row);self.button("Iniciar tarefa",self.issue,row);v.addLayout(row);self.tabs.addTab(w,"01  Objetivo e lacunas")
        w=QWidget();v=QVBoxLayout(w);self.kind=QLabel("Aguardando tarefa.");v.addWidget(self.kind);self.prompt=QLabel("Escolha uma competência e inicie.");self.prompt.setObjectName("prompt");self.prompt.setWordWrap(True);v.addWidget(self.prompt,1);self.help=QTextEdit();self.help.setReadOnly(True);v.addWidget(self.help,1);self.button("Demonstração / explicação (somente treino)",self.hint,v)
        self.response=QLineEdit();self.response.setPlaceholderText("Resposta inteira; sem dados pessoais");v.addWidget(self.response);self.button("Corrigir e registrar evidência",self.answer,v);self.tabs.addTab(w,"02  Lição e exercício")
        w=QWidget();v=QVBoxLayout(w);self.metrics=QListWidget();self.metrics.setWordWrap(True);v.addWidget(self.metrics,1);row=QHBoxLayout();self.button("Consultar desempenho por competência",self.refresh,row);self.button("Ir à próxima revisão",self.review,row);self.button("Nova tarefa / transferência",self.issue,row);v.addLayout(row)
        self.agenda_text=QLabel("Agenda simulada: consulte as revisões antes de selecionar a próxima.");self.agenda_text.setWordWrap(True);v.addWidget(self.agenda_text)
        agenda_row=QHBoxLayout();self.button("Consultar agenda",self.show_agenda,agenda_row);self.button("Selecionar próxima revisão",self.select_agenda,agenda_row);v.addLayout(agenda_row)
        self.compare=QTextEdit();self.compare.setReadOnly(True);v.addWidget(self.compare,1);row=QHBoxLayout();self.button("Comparar políticas em fixture",self.compare_policies,row);self.button("Exportar agregados fictícios",self.export_summary,row);v.addLayout(row);self.tabs.addTab(w,"03  Feedback e revisão")
    def require_profile(self):
        if self.profile is None:raise ValueError("Abra um perfil fictício")
        return self.profile
    def reload_profiles(self):
        selected=self.profile;self.profiles.clear()
        for p in self.lab.profiles():self.profiles.addItem("LAB-"+p["id"][:8]+" · "+label(p["policy"]),p["id"])
        if selected:
            i=self.profiles.findData(selected)
            if i>=0:self.profiles.setCurrentIndex(i)
    def clear_task(self):
        self.agenda_text.setText("Agenda simulada: consulte o perfil atual.")
        self.ticket=None;self.kind.setText("Aguardando tarefa.");self.prompt.setText("Escolha uma competencia e inicie.")
        self.help.clear();self.response.clear();self.objective.clear();self.compare.clear()
    def create(self):
        self.profile=self.lab.create(self.policy.currentData(),self.consent.isChecked());self.clear_task();self.reload_profiles();self.refresh()
    def open(self):
        self.profile=self.profiles.currentData();self.require_profile();self.clear_task();self.refresh()
    def revoke(self):
        if QMessageBox.question(self,"Revogar","Revogar consentimento deste perfil fictício?")!=QMessageBox.StandardButton.Yes:return
        self.lab.revoke(self.require_profile());self.profile=None;self.clear_task();self.reload_profiles();self.metrics.clear();self.status.setText("Consentimento revogado; acesso bloqueado.")
    def plan(self):
        p=self.require_profile();s=self.lab.select(p,self.comp.currentData(),self.day.text());self.objective.setPlainText("Objetivo: "+COMP[s["competence"]]["title"]+"\nPróxima etapa: "+label(s["action"])+"\n"+s["reason"]);self.status.setText("Plano calculado a partir de evidência registrada.");return s
    def prereq(self):
        s=self.plan()
        if s["action"]!="prerequisite":raise ValueError("Não há pré-requisito atualmente")
        self.comp.setCurrentIndex(self.comp.findData(s["competence"]));self.plan()
    def issue(self):
        p=self.require_profile();self.ticket=self.lab.issue(p,self.comp.currentData(),self.day.text());t=self.ticket
        self.agenda_text.setText("Agenda simulada: consulte novamente após a tarefa.");self.kind.setText(label(t["role"])+" · "+label(t["strategy"])+" · "+COMP[t["comp"]]["title"]);self.prompt.setText(t["prompt"]);self.help.clear();self.response.clear();self.tabs.setCurrentIndex(1);self.status.setText("Tarefa inédita de laboratório; resposta não revelada.")
    def hint(self):
        if self.ticket is None:raise ValueError("Inicie uma tarefa")
        self.help.setPlainText(self.lab.hint(self.require_profile(),self.ticket["id"]));self.status.setText("Dica registrada: acerto assistido não conta como independente.")
    def answer(self):
        if self.ticket is None:raise ValueError("Inicie uma tarefa")
        try:a=int(self.response.text().strip())
        except Exception:raise ValueError("Forneça somente número inteiro")
        r=self.lab.answer(self.require_profile(),self.ticket["id"],a);self.ticket=None;self.help.setPlainText(r["feedback"]+"\n"+r["explanation"]);self.refresh();self.status.setText(r["feedback"])
    def refresh(self):
        p=self.require_profile();rows=self.lab.status(p);self.metrics.clear();self.agenda_text.setText("Agenda simulada: consulte o perfil atual.")
        for r in rows:
            self.metrics.addItem(f'{COMP[r["competence"]]["title"]}: treino {r["trainUnaidedCorrect"]}/{r["trainAttempts"]} sem ajuda | avaliação {r["baselineCorrect"]}/{r["baselineAttempts"]} | retenção {r["retentionCorrect"]}/{r["retentionAttempts"]} | transferência {r["transferCorrect"]}/{r["transferAttempts"]} | próxima: {r["nextReview"] or "ausência de evidência"} | critério laboratorial: '+("observado" if r["labCriterion"] else "não demonstrado"))
        self.status.setText("Métricas de laboratório; não inferem aptidão geral.")
    def review(self):
        p=self.require_profile();r=next(v for v in self.lab.status(p) if v["competence"]==self.comp.currentData())
        if not r["nextReview"]:raise ValueError("Sem revisão agendada; obtenha evidência de treino")
        proposed=max(self.day.text(),r["nextReview"])
        self.lab.select(p,self.comp.currentData(),proposed) # validate before touching form
        self.day.setText(proposed);self.plan()
    def show_agenda(self):
        a=self.lab.review_agenda(self.require_profile(),self.day.text())
        labels={"due":"vence hoje","overdue":"atrasada","future":"agendada","remediation":"retomar treino","blocked_prerequisite":"prerequisito pendente","no_schedule":"não agendada"}
        lines=[f'{COMP[r["competence"]]["title"]}: {labels[r["state"]]} · {r["nextReview"] or "sem data"}' for r in a["items"]]
        rec=a["recommendation"]
        if rec:lines.append(f'Proposta: {COMP[rec["competence"]]["title"]} · {label(rec["action"])} · {rec["day"]}')
        self.agenda_text.setText(" | ".join(lines));self.status.setText("Agenda consultiva; nenhuma tarefa ou data alterada.");return a
    def select_agenda(self):
        a=self.show_agenda();rec=a["recommendation"]
        if rec is None:raise ValueError("Nenhuma revisão elegível. Obtenha evidência de treino.")
        self.lab.select(self.require_profile(),rec["competence"],rec["day"])
        self.comp.setCurrentIndex(self.comp.findData(rec["competence"]));self.day.setText(rec["day"]);self.plan()
        self.status.setText("Proposta selecionada na bancada; inicie a tarefa explicitamente.")
    def compare_policies(self):
        with tempfile.TemporaryDirectory() as d:r=compare_synthetic(Lab(Path(d)/"fixture.sqlite"))
        a=r["result"]["adaptive"]["trace"];b=r["result"]["fixed"]["trace"]
        self.compare.setPlainText("Mesmo roteiro de respostas fictícias; sem alegação de ganho pedagógico.\n"+"\n".join(f'{i+1}. {label(u["role"])}: adaptativa={label(u["strategy"])} | fixa={label(v["strategy"])} | resposta={"correta" if u["correct"] else "erro"}' for i,(u,v) in enumerate(zip(a,b))))
        return r
    def export_summary(self):
        p=self.require_profile();f,_=QFileDialog.getSaveFileName(self,"Exportar agregados fictícios","","JSON (*.json)")
        if f:
            path=Path(f)
            if path.exists():raise ValueError("Escolha nome novo; não sobrescreve")
            with path.open("x",encoding="utf-8") as out:out.write(json.dumps(self.lab.aggregate(p),ensure_ascii=False,indent=2))
            self.status.setText("Agregado local exportado; sem transferência externa.")
def main():
    import argparse
    parser=argparse.ArgumentParser(description="QUIRON P25 - laboratorio sintetico")
    parser.add_argument("--version",action="version",version="QUIRON 0.2.0 candidato")
    parser.add_argument("--profile",type=Path,default=BASE/"dados-r011-candidate"/"lab.sqlite",help="banco sintetico explicito")
    args=parser.parse_args()
    app=QApplication([sys.argv[0]]);app.setApplicationName("QUÍRON");w=App(Lab(args.profile));w.show();return app.exec()
if __name__=="__main__":raise SystemExit(main())

