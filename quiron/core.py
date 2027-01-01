"""Evidence-based pedagogy lab for synthetic profiles only. No diagnoses, real learners or network."""
from __future__ import annotations
import sqlite3, hashlib, json, secrets, re
from pathlib import Path
from contextlib import contextmanager
from datetime import date, timedelta

COMP={"place":{"title":"Valor posicional","pre":None},"sum":{"title":"Adição inteira","pre":"place"},"ratio":{"title":"Proporções simples","pre":"sum"}}
ROLES=("baseline","train","retention","transfer")
STRATEGIES=("recall","worked","explanation","practice","assessment")
INTERVAL=(1,3,7,14,30)
def require(v,m):
    if not v: raise ValueError(m)
def dateval(s):
    require(isinstance(s,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",s),"Data sintética inválida")
    return date.fromisoformat(s)
def hashof(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def idval(s):
    require(isinstance(s,str) and re.fullmatch(r"[a-f0-9]{32}",s),"ID inválido");return s
def exact_answer(s):
    require(type(s) is int and -1000000<=s<=1000000,"Resposta inteira fora dos limites");return s
def make_item(comp,role,ordinal):
    require(comp in COMP and role in ROLES and type(ordinal) is int and 1<=ordinal<=5000,"Item inválido")
    # Nonoverlapping namespaces by role and ordinal. Distinct operands not just prompt labels.
    n=(ordinal-1)*len(ROLES)+ROLES.index(role)+1
    a=10+n; b=2+(n%7); c=3+(n%9)
    if comp=="place":
        v=(n*17+123)
        if role=="transfer":
            ans=v//10;q=f"Um depósito agrupa {v} peças em caixas de 10. Quantas caixas completas?"
            explain="Divida por dez e descarte o resto. Exemplo: 47 peças = 4 caixas."
        elif role=="retention":
            ans=v//10;q=f"Sem consultar notas: quantos grupos de 10 cabem inteiramente em {v}?"
            explain="Cada dezena completa equivale a um grupo de dez."
        else:
            ans=v//10;q=f"Quantas dezenas completas existem em {v}?"
            explain="Exemplo resolvido: 43 contém 4 dezenas completas e 3 unidades."
        sig=[comp,v]
    elif comp=="sum":
        ans=a+b
        if role=="transfer":q=f"Uma prateleira tem {a} livros; chegam {b}. Quantos há agora?"
        elif role=="retention":q=f"Calcule de memória: {a} + {b}."
        else:q=f"Some {a} e {b}."
        explain="Exemplo resolvido: 12 + 7 = 19. Some unidades, depois dezenas."
        sig=[comp,sorted((a,b))]
    else:
        ans=a*b
        if role=="transfer":q=f"Cada pacote contém {a} peças. Quanto há em {b} pacotes?"
        elif role=="retention":q=f"Sem ajuda: {b} grupos iguais a {a} totalizam quanto?"
        else:q=f"Uma unidade vale {a}. Qual o valor de {b} unidades?"
        explain="Exemplo: 3 unidades de 8 totalizam 3 × 8 = 24. Multiplique a quantidade pelo valor por unidade."
        sig=[comp,a,b]
    return {"prompt":q,"answer":ans,"explanation":explain,"signature":hashof(sig)}
DDL="""
CREATE TABLE IF NOT EXISTS profile(id TEXT PRIMARY KEY, policy TEXT NOT NULL, consent INTEGER NOT NULL, synthetic INTEGER NOT NULL CHECK(synthetic=1));
CREATE TABLE IF NOT EXISTS ticket(id TEXT PRIMARY KEY, profile TEXT NOT NULL REFERENCES profile(id), comp TEXT NOT NULL,role TEXT NOT NULL,strategy TEXT NOT NULL, day TEXT NOT NULL,ordinal INTEGER NOT NULL,signature TEXT NOT NULL,prompt TEXT NOT NULL,answer INTEGER NOT NULL,explanation TEXT NOT NULL,assisted INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'open', UNIQUE(profile,signature));
CREATE UNIQUE INDEX IF NOT EXISTS one_open ON ticket(profile) WHERE status='open';
CREATE TABLE IF NOT EXISTS attempt(ticket TEXT PRIMARY KEY REFERENCES ticket(id),profile TEXT NOT NULL REFERENCES profile(id),comp TEXT NOT NULL,role TEXT NOT NULL,strategy TEXT NOT NULL,day TEXT NOT NULL,signature TEXT NOT NULL,correct INTEGER NOT NULL,assisted INTEGER NOT NULL, UNIQUE(profile,signature));
CREATE TABLE IF NOT EXISTS review(profile TEXT NOT NULL REFERENCES profile(id),comp TEXT NOT NULL,level INTEGER NOT NULL,due TEXT NOT NULL, PRIMARY KEY(profile,comp));
"""
class Lab:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as db:db.executescript(DDL)
    @contextmanager
    def tx(self,write=True):
        c=sqlite3.connect(self.path,timeout=5,isolation_level=None);c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield c
            if c.in_transaction:c.commit()
        except BaseException:
            if c.in_transaction:c.rollback()
            raise
        finally:c.close()
    def create(self,policy,consent,synthetic=True):
        require(consent is True and synthetic is True,"Somente perfil fictício explicitamente autorizado")
        require(policy in ("adaptive","fixed"),"Política inválida");i=secrets.token_hex(16)
        with self.tx() as db:db.execute("INSERT INTO profile VALUES(?,?,1,1)",(i,policy))
        return i
    def profiles(self):
        with self.tx(False) as db:return [dict(r) for r in db.execute("SELECT id,policy,consent FROM profile WHERE consent=1 ORDER BY id")]
    def active(self,db,p):
        r=db.execute("SELECT * FROM profile WHERE id=?",(idval(p),)).fetchone()
        require(r and r["consent"]==1 and r["synthetic"]==1,"Perfil inexistente ou consentimento revogado")
        return r
    def revoke(self,p):
        with self.tx() as db:
            self.active(db,p);db.execute("UPDATE profile SET consent=0 WHERE id=?",(p,));db.execute("UPDATE ticket SET status='cancelled' WHERE profile=? AND status='open'",(p,))
    def rows(self,db,p,c):
        return [dict(r) for r in db.execute("SELECT * FROM attempt WHERE profile=? AND comp=? ORDER BY rowid",(p,c))]
    def progress(self,db,p,c,today=None):
        rows=self.rows(db,p,c)
        train=[r for r in rows if r["role"]=="train"];good=[r for r in train if r["correct"] and not r["assisted"]]
        failed=[i for i,r in enumerate(rows) if r["role"] in ("retention","transfer") and not r["correct"]]
        remediation_pending=bool(failed and not any(r["role"]=="train" and r["correct"] and not r["assisted"] for r in rows[failed[-1]+1:]))
        ready=len(good)>=2 and bool(train) and train[-1]["correct"] and not train[-1]["assisted"] and not remediation_pending
        retained=[r for r in rows if r["role"]=="retention"];trans=[r for r in rows if r["role"]=="transfer"];baseline=[r for r in rows if r["role"]=="baseline"]
        scheduled=db.execute("SELECT level,due FROM review WHERE profile=? AND comp=?",(p,c)).fetchone()
        latest_ret=bool(retained and retained[-1]["correct"] and not retained[-1]["assisted"])
        latest_transfer=bool(trans and trans[-1]["correct"] and not trans[-1]["assisted"])
        return {"competence":c,"trainAttempts":len(train),"trainUnaidedCorrect":len(good),"trainAssisted":sum(r["assisted"] for r in train),"baselineAttempts":len(baseline),"baselineCorrect":sum(r["correct"] for r in baseline),"retentionAttempts":len(retained),"retentionCorrect":sum(r["correct"] for r in retained),"transferAttempts":len(trans),"transferCorrect":sum(r["correct"] for r in trans),"ready":bool(ready),"remediationPending":remediation_pending,"retainedObserved":latest_ret,"transferObserved":latest_transfer,"labCriterion":bool(ready and latest_ret and latest_transfer),"nextReview":scheduled["due"] if scheduled else None,"reviewLevel":scheduled["level"] if scheduled else None,"lastTrain":dict(train[-1]) if train else None}
    def status(self,p):
        with self.tx(False) as db:self.active(db,p);return [self.progress(db,p,c) for c in COMP]
    def select(self,p,c,day):
        t=dateval(day)
        require(c in COMP,"Competência inválida")
        with self.tx(False) as db:
            profile=self.active(db,p)
            last=db.execute("SELECT day FROM ticket WHERE profile=? ORDER BY rowid DESC LIMIT 1",(p,)).fetchone()
            require(not last or t>=dateval(last["day"]),"Relogio sintetico retrocedeu")
            opened=db.execute("SELECT * FROM ticket WHERE profile=? AND status='open'",(p,)).fetchone()
            if opened:
                require(opened["comp"]==c and opened["day"]==day,"Existe tarefa pendente; corrija antes de trocar")
                return {"action":opened["role"],"competence":c,"strategy":opened["strategy"],"reason":"Retomar tarefa pendente; nenhum item adicional emitido."}
            return self._select(db,p,c,t,profile["policy"])
    def _select(self,db,p,c,t,policy):
        # Walk the complete prerequisite chain: an earlier skill can lose
        # readiness after failed retention even when its child is still ready.
        pre=COMP[c]["pre"];unready=None
        while pre is not None:
            if not self.progress(db,p,pre)["ready"]:unready=pre
            pre=COMP[pre]["pre"]
        if unready:return {"action":"prerequisite","competence":unready,"reason":"Pré-requisito da cadeia com treino insuficiente; não inferir capacidade."}
        rows=self.rows(db,p,c);st=self.progress(db,p,c)
        if rows and t<dateval(rows[-1]["day"]):raise ValueError("Relógio sintético retrocedeu")
        if not st["baselineAttempts"]:return {"action":"baseline","competence":c,"strategy":"assessment","reason":"Sem evidência inicial; medir separadamente."}
        if st["ready"] and not st["remediationPending"] and st["nextReview"] and t>=dateval(st["nextReview"]):return {"action":"retention","competence":c,"strategy":"recall","reason":"Revisão espaçada vencida; recuperação sem dicas."}
        if st["remediationPending"]:
            return {"action":"train","competence":c,"strategy":"worked" if policy=="adaptive" else "practice","reason":"Avaliação independente falhou; retomar treino antes da nova prova."}
        if st["ready"] and not st["transferObserved"]:return {"action":"transfer","competence":c,"strategy":"assessment","reason":"Tarefa inédita e sem auxílio; não contar como treino."}
        last=st["lastTrain"]
        if policy=="fixed":strategy="practice";why="Sequência fixa de prática, não reage ao erro."
        elif not last:strategy="worked";why="Primeiro treino: exemplo resolvido."
        elif not last["correct"]:strategy="worked";why="Erro observado: retomar demonstração e exemplo diferente."
        elif last["assisted"]:strategy="explanation";why="Acerto assistido: praticar com explicação opcional, evidência ainda insuficiente."
        else:strategy="practice";why="Acerto independente: praticar novo item."
        return {"action":"train","competence":c,"strategy":strategy,"reason":why}
    def issue(self,p,c,day):
        t=dateval(day);require(c in COMP,"Competência inválida")
        with self.tx() as db:
            prof=self.active(db,p);last=db.execute("SELECT day FROM ticket WHERE profile=? ORDER BY rowid DESC LIMIT 1",(p,)).fetchone()
            require(not last or t>=dateval(last["day"]),"Relógio sintético retrocedeu")
            opened=db.execute("SELECT * FROM ticket WHERE profile=? AND status='open'",(p,)).fetchone()
            if opened:
                require(opened["comp"]==c and opened["day"]==day,"Existe tarefa pendente; corrija antes de trocar");return self.public(opened)
            selected=self._select(db,p,c,t,prof["policy"]);require(selected["action"]!="prerequisite","Pré-requisito pendente: "+COMP[selected["competence"]]["title"])
            role=selected["action"];strategy=selected["strategy"]
            n=db.execute("SELECT count(*) FROM ticket WHERE profile=? AND comp=? AND role=?",(p,c,role)).fetchone()[0]+1
            item=make_item(c,role,n);ticket=secrets.token_hex(16)
            db.execute("INSERT INTO ticket(id,profile,comp,role,strategy,day,ordinal,signature,prompt,answer,explanation) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(ticket,p,c,role,strategy,day,n,item["signature"],item["prompt"],item["answer"],item["explanation"]))
            r=db.execute("SELECT * FROM ticket WHERE id=?",(ticket,)).fetchone();return self.public(r)
    @staticmethod
    def public(r):
        return {k:r[k] for k in ("id","comp","role","strategy","day","signature","prompt","assisted")}
    def hint(self,p,ticket):
        with self.tx() as db:
            self.active(db,p);r=db.execute("SELECT * FROM ticket WHERE id=? AND profile=? AND status='open'",(idval(ticket),p)).fetchone()
            require(r and r["role"]=="train","Dica proibida em avaliação, retenção e transferência")
            db.execute("UPDATE ticket SET assisted=1 WHERE id=?",(ticket,));return r["explanation"]
    def answer(self,p,ticket,response):
        response=exact_answer(response)
        with self.tx() as db:
            self.active(db,p);r=db.execute("SELECT * FROM ticket WHERE id=? AND profile=? AND status='open'",(idval(ticket),p)).fetchone()
            require(r is not None,"Tarefa inexistente, já corrigida ou fora do perfil")
            good=int(response==r["answer"]);db.execute("INSERT INTO attempt VALUES(?,?,?,?,?,?,?,?,?)",(ticket,p,r["comp"],r["role"],r["strategy"],r["day"],r["signature"],good,r["assisted"]));db.execute("UPDATE ticket SET status='done' WHERE id=?",(ticket,))
            t=dateval(r["day"]);c=r["comp"]
            if r["role"]=="train" and good and not r["assisted"]:
                if self.progress(db,p,c)["ready"] and not db.execute("SELECT 1 FROM review WHERE profile=? AND comp=?",(p,c)).fetchone():
                    db.execute("INSERT INTO review VALUES(?,?,0,?)",(p,c,(t+timedelta(days=INTERVAL[0])).isoformat()))
            if r["role"]=="retention":
                prev=db.execute("SELECT level FROM review WHERE profile=? AND comp=?",(p,c)).fetchone();level=min((prev["level"] if prev else 0)+1,len(INTERVAL)-1) if good and not r["assisted"] else 0
                db.execute("INSERT INTO review VALUES(?,?,?,?) ON CONFLICT(profile,comp) DO UPDATE SET level=excluded.level,due=excluded.due",(p,c,level,(t+timedelta(days=INTERVAL[level])).isoformat()))
            return {"correct":bool(good),"role":r["role"],"assisted":bool(r["assisted"]),"explanation":r["explanation"],"feedback":"Correto." if good else "Resposta esperada: "+str(r["answer"])+". Revise o exemplo; o próximo item será diferente.","status":self.progress(db,p,c)}
    def review_agenda(self,p,day):
        """Snapshot read-only of the simulated spaced-review agenda.
        Historical laboratory evidence never becomes a diagnosis; overdue
        status is separate. Neither issuing nor advancing the clock occurs.
        """
        today=dateval(day)
        with self.tx(False) as db:
            prof=self.active(db,p)
            last=db.execute("SELECT day FROM ticket WHERE profile=? ORDER BY rowid DESC LIMIT 1",(p,)).fetchone()
            require(not last or today>=dateval(last["day"]),"Relogio sintetico retrocedeu")
            pending=db.execute("SELECT comp,day,role,strategy FROM ticket WHERE profile=? AND status='open'",(p,)).fetchone()
            items=[];remediation=[];due=[];future=[];blocked=[]
            for comp in COMP:
                st=self.progress(db,p,comp)
                plan=self._select(db,p,comp,today,prof["policy"])
                d=dateval(st["nextReview"]) if st["nextReview"] else None
                delta=(d-today).days if d else None
                blocker=plan["competence"] if plan["action"]=="prerequisite" else None
                if blocker:
                    state="blocked_prerequisite"
                    if d is not None and delta<=0:blocked.append((d,comp,blocker))
                elif st["remediationPending"]:
                    state="remediation";remediation.append(comp)
                elif d is None:state="no_schedule"
                elif delta<0:
                    state="overdue"
                    if plan["action"]=="retention":due.append((d,comp))
                elif delta==0:
                    state="due"
                    if plan["action"]=="retention":due.append((d,comp))
                else:
                    state="future"
                    if st["ready"]:future.append((d,comp))
                items.append({"competence":comp,"state":state,"nextReview":st["nextReview"],"daysUntilReview":delta,"blockedBy":blocker,"historicalLabCriterion":st["labCriterion"],"nextPlannedAction":plan["action"]})
            recommendation=None
            if pending:
                recommendation={"action":"resume","competence":pending["comp"],"day":pending["day"],"role":pending["role"],"reason":"pending_ticket"}
            elif remediation:
                c=remediation[0];recommendation={"action":"train","competence":c,"day":day,"reason":"remediation_before_evidence"}
            elif due:
                d,c=min(due);recommendation={"action":"retention","competence":c,"day":day,"reason":"oldest_due_review"}
            elif blocked:
                _,_,c=min(blocked)
                # The selected prerequisite may itself need evaluation before
                # the intended review. Return its actual planned action.
                action=self._select(db,p,c,today,prof["policy"])["action"]
                recommendation={"action":action,"competence":c,"day":day,"reason":"prerequisite_before_review"}
            elif future:
                d,c=min(future)
                recommendation={"action":"retention","competence":c,"day":d.isoformat(),"reason":"next_simulated_review"}
            body={"schema":"quiron.synthetic-review-agenda/1","asOf":day,"synthetic":True,"diagnostic":False,"transferAuthorized":False,"items":items,"recommendation":recommendation,"readOnly":True}
            return {**body,"receiptSha256":hashof(body)}
    def aggregate(self,p):
        rows=self.status(p);return {"schema":"quiron.synthetic-summary/1","synthetic":True,"diagnostic":False,"transferAuthorized":False,"competences":[{k:v for k,v in r.items() if k!="lastTrain"} for r in rows]}
def fixture_answer(dbfile,ticket):
    """Explicit testing oracle, never wired to learner UI."""
    d=sqlite3.connect(dbfile)
    try:return d.execute("SELECT answer FROM ticket WHERE id=?",(ticket,)).fetchone()[0]
    finally:d.close()
def compare_synthetic(lab,day="2026-01-01"):
    # Identical fixed error sequence across policies. Trace difference is policy behavior, not efficacy.
    result={}
    for policy in ("adaptive","fixed"):
        p=lab.create(policy,True);trace=[]
        for i in range(4):
            t=lab.issue(p,"place",day);a=fixture_answer(lab.path,t["id"]);correct=i in (0,2,3);r=lab.answer(p,t["id"],a if correct else a+1)
            trace.append({"role":t["role"],"strategy":t["strategy"],"correct":r["correct"]})
        t=lab.issue(p,"place",day);a=fixture_answer(lab.path,t["id"]);r=lab.answer(p,t["id"],a)
        trace.append({"role":t["role"],"strategy":t["strategy"],"correct":r["correct"],"novel":True})
        result[policy]={"trace":trace,"summary":lab.aggregate(p)["competences"][0]}
    return {"schema":"quiron.synthetic-policy-comparison/1","result":result,"sameScriptedAnswers":True,"efficacyClaim":False,"diagnostic":False}

