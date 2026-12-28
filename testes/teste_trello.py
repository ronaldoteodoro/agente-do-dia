import os,sys,tempfile,sqlite3
tmp=tempfile.mkdtemp()
os.environ.update(PASTA_DADOS=tmp,TELEGRAM_CHAT_ID="42",TELEGRAM_TOKEN="x",TRELLO_CHAVE="k",TRELLO_TOKEN="t",TRELLO_QUADRO="https://trello.com/b/AbC/nome")
# banco da versão instalada, sem as colunas novas
o=sqlite3.connect(tmp+"/agente.db"); o.execute("CREATE TABLE tarefas(id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, data TEXT, hora TEXT, prioridade INTEGER NOT NULL DEFAULT 0, feita_em TEXT, criada_em TEXT NOT NULL)")
o.execute("INSERT INTO tarefas VALUES(1,'antiga','2026-12-28',NULL,0,NULL,'x'),(2,'antiga feita',NULL,NULL,0,'x','x')"); o.commit(); o.close()
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import agente as a
LS=[]; C={}; N0=[-1]; cai=[False]; reqs=[]
class R:
    def __init__(s,j,c=200): s.j=j; s.status_code=c; s.ok=c<400
    def json(s): return s.j
def req(m,url,headers,timeout,params=None,json=None):
    if cai[0]: raise a.requests.ConnectionError()
    assert "k" in headers["Authorization"] and "t=" not in url
    p=url.split("/1/")[1]; reqs.append((m,p))
    if p=="boards/AbC/lists": return R(LS+[{"id":"N","name":"A Fazer"},{"id":"M","name":"Andamento"},{"id":"F","name":"Feito"}])
    if p=="boards/AbC/cards": return R([c for c in C.values() if not c.get("closed")])
    if p=="lists/N": return R({"pos":10,"idBoard":"B"})
    if p=="lists/N/cards": return R([c for c in C.values() if c["idList"]=="N" and not c.get("closed")])
    if (m,p)==("POST","lists"): assert json=={"name":"Fazer Hoje","idBoard":"B","pos":11}; LS.append({"id":"H","name":json["name"]}); return R(LS[-1])
    if m=="POST": N0[0]+=1; i="c%d"%N0[0]; C[i]={"id":i,**json}; return R(C[i])
    i=p.split("/")[1]
    if i not in C: return R(None,404)
    C[i].update(json or {}); return R(C[i])
a.requests.request=req
db=a.abrir_banco(); a.abrir_banco()
T=lambda w="1": [tuple(r) for r in db.execute("SELECT titulo,data,hora,feita_em IS NOT NULL FROM tarefas WHERE "+w)]
a.sincronizar(db); assert len(C)==1 and C["c0"]["due"]=="2026-12-28T23:59:00-03:00",C
a.executar(db,"adicionar_tarefa",{"titulo":"oficina","data":"2026-12-29","hora":"10:00"})
cai[0]=True; a.sincronizar(db); assert a.meta(db,"trello_erro") and len(C)==1
cai[0]=False; a.sincronizar(db); a.sincronizar(db); assert len(C)==2 and not a.meta(db,"trello_erro")
w=[r for r in reqs if r[0]!="GET"]; a.sincronizar(db); assert w==[r for r in reqs if r[0]!="GET"]  # sem escrita repetida
C["x"]={"id":"x","name":"do trello","due":"2026-12-28T14:30:00.000Z","dueComplete":False,"idList":"N"}
C["y"]={"id":"y","name":"outra lista","due":None,"dueComplete":False,"idList":"M"}
a.sincronizar(db); assert ("do trello","2026-12-28","11:30",0) in T() and not T("titulo='outra lista'")
C["c1"].update(idList="M",name="oficina VW"); a.sincronizar(db); assert ("oficina VW","2026-12-29","10:00",0) in T()
C["x"]["idList"]="F"; a.sincronizar(db); assert T("titulo='do trello'")[0][3]==1
C["x"]["idList"]="N"; a.sincronizar(db); assert T("titulo='do trello'")[0][3]==0
a.executar(db,"concluir_tarefa",{"id":1}); a.sincronizar(db); assert C["c0"]["idList"]=="F" and C["c0"]["dueComplete"]
a.executar(db,"reagendar_tarefa",{"id":3,"data":"2026-12-30"}); a.sincronizar(db); assert C["c1"]["due"].startswith("2026-12-30T10:00") and C["c1"]["idList"]=="M"
i=db.execute("SELECT id FROM tarefas WHERE card_id='x'").fetchone()[0]
a.executar(db,"remover_tarefa",{"id":i}); a.sincronizar(db); assert C["x"]["closed"] and not T("card_id='x'")
C["c1"]["closed"]=True; a.sincronizar(db); assert T("card_id='c1'")[0][3]==1
a.executar(db,"adicionar_tarefa",{"titulo":"z"}); a.sincronizar(db); k=db.execute("SELECT id,card_id FROM tarefas WHERE titulo='z'").fetchone(); del C[k[1]]
a.executar(db,"reagendar_tarefa",{"id":k[0],"data":"2027-01-01"}); a.sincronizar(db); assert not a.meta(db,"trello_erro") and T("titulo='z'")[0][3]==1
from datetime import datetime,timedelta
R0=[datetime(2026,12,28,9,0,tzinfo=a.FUSO)]; a.agora=lambda:R0[0]
n0=len(C)
a.executar(db,"adicionar_rotina",{"titulo":"passear","hora":"07:30"}); a.executar(db,"adicionar_rotina",{"titulo":"lixo","dias":[3]})
a.sincronizar(db); a.sincronizar(db); assert len(C)==n0+1
rid,k=db.execute("SELECT id,card_id FROM rotinas WHERE titulo='passear'").fetchone(); c=C[k]; assert c["name"]=="🔁 passear" and c["due"].startswith("2026-12-28T07:30") and c["idList"]=="N"
assert not T("titulo LIKE '%passear%'")   # nao importa a propria rotina como tarefa
F=lambda: db.execute("SELECT count(*) FROM rotina_feita WHERE rotina_id=? AND data=?",(rid,R0[0].date().isoformat())).fetchone()[0]
a.executar(db,"concluir_rotina",{"id":rid}); a.sincronizar(db); assert c["idList"]=="F" and c["dueComplete"]
c.update(idList="N",dueComplete=False); a.sincronizar(db); assert F()==0
c.update(idList="F",name="🔁 passear 2x"); a.sincronizar(db); assert F()==1 and db.execute("SELECT titulo FROM rotinas WHERE id=?",(rid,)).fetchone()[0]=="passear 2x"
R0[0]+=timedelta(days=1); a.sincronizar(db); assert F()==0 and c["idList"]=="N" and not c["dueComplete"] and c["due"].startswith("2026-12-29") and len(C)==n0+1
c["closed"]=True; a.sincronizar(db); assert F()==1
R0[0]+=timedelta(days=1); a.sincronizar(db); assert c["closed"] is False and F()==0
R0[0]+=timedelta(days=1); del C[k]; a.sincronizar(db); assert len(C)==n0+2 and F()==0, (len(C),n0)  # recria passear + abre lixo (quinta)
k=db.execute("SELECT card_id FROM rotinas WHERE id=?",(rid,)).fetchone()[0]
a.executar(db,"remover_rotina",{"id":rid}); a.sincronizar(db); assert C[k]["closed"] and not a.meta(db,"trello_erro")
hj=R0[0].date().isoformat(); am=(R0[0]+timedelta(days=1)).date().isoformat()
env=[]; a.enviar=lambda t,**k: env.append(t); a.gerar=lambda d:[]; a.imprimir=lambda l:None
ad=lambda n,**k:a.executar(db,"adicionar_tarefa",{"titulo":n,**k})
ad("hj",data=hj); ad("atras",data="2026-12-20"); ad("sem"); ad("amanha",data=am); ad("andando",data=hj)
a.executar(db,"adicionar_rotina",{"titulo":"rot"}); a.sincronizar(db)
L=lambda n:[c for c in C.values() if c["name"].endswith(n)][-1]
L("andando")["idList"]="M"
a.tratar_mensagem(db,"/imprimir"); a.sincronizar(db); assert not LS and L("hj")["idList"]=="N"
R0[0]=R0[0].replace(hour=7,minute=0); a.meta(db,"tentativa",0)
def falha(l): raise RuntimeError("sem papel")
a.imprimir=falha; a.talvez_imprimir(db); assert L("hj")["idList"]=="N"
a.imprimir=lambda l:None; a.meta(db,"tentativa",0)
real=a.mover_plano
def quebra(*x): raise RuntimeError("caiu")
a.mover_plano=quebra; a.talvez_imprimir(db); assert a.meta(db,"impresso")==hj and a.meta(db,"mover")==hj
a.mover_plano=real; a.sincronizar(db)     # tenta de novo sozinho
assert [L(n)["idList"] for n in ("hj","atras","sem","amanha","andando","rot")]==["H","H","N","N","M","H"],[L(n) for n in ("hj","atras","sem","amanha","andando","rot")]
assert len(LS)==1 and not a.meta(db,"mover") and T("titulo='hj'")[0][3]==0
ad("tarde",data=hj); a.sincronizar(db); assert L("tarde")["idList"]=="N"
a.tratar_mensagem(db,"/planejar"); assert L("tarde")["idList"]=="H" and "Fazer Hoje" in env[-1] and len(LS)==1
i=lambda n:db.execute("SELECT id FROM tarefas WHERE titulo=?",(n,)).fetchone()[0]
a.executar(db,"reagendar_tarefa",{"id":i("hj"),"data":am}); a.executar(db,"reagendar_tarefa",{"id":i("andando"),"data":am}); a.sincronizar(db)
assert L("hj")["idList"]=="N" and L("andando")["idList"]=="M"
a.executar(db,"concluir_tarefa",{"id":i("atras")}); a.sincronizar(db); assert L("atras")["idList"]=="F"
R0[0]+=timedelta(days=1); a.sincronizar(db); assert L("rot")["idList"]=="N" and L("tarde")["idList"]=="H"
a.meta(db,"tentativa",0); a.talvez_imprimir(db); assert L("rot")["idList"]=="H" and L("hj")["idList"]=="H" and L("amanha")["idList"]=="H"
assert not a.meta(db,"trello_erro")
a.LISTA_FEITO="Pronto"; a.sincronizar(db); print(a.meta(db,"trello_erro"))
print("TRELLO OK")
