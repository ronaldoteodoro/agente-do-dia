import os, sys, tempfile, http.server, threading
from datetime import datetime, timedelta
tmp = tempfile.mkdtemp()
ICS = b"""BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\nBEGIN:VEVENT\r\nUID:1\r\nDTSTART:20261207T123000Z\r\nDTEND:20261207T130000Z\r\nRRULE:FREQ=WEEKLY;BYDAY=MO\r\nSUMMARY:Reuni\xc3\xa3o semanal da equipe de pagamentos\r\nLOCATION:Google Meet\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:2\r\nDTSTART;VALUE=DATE:20261228\r\nDTEND;VALUE=DATE:20261229\r\nSUMMARY:Anivers\xc3\xa1rio da Ana\r\nEND:VEVENT\r\nBEGIN:VEVENT\r\nUID:3\r\nSTATUS:CANCELLED\r\nDTSTART:20261228T200000Z\r\nDTEND:20261228T210000Z\r\nSUMMARY:CANCELADO\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(ICS)
    def log_message(s,*a): pass
srv = http.server.HTTPServer(("127.0.0.1",0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
lp = tmp+"/lp0"; open(lp,"w").close()
os.environ.update(PASTA_DADOS=tmp, TELEGRAM_CHAT_ID="42", TELEGRAM_TOKEN="x", IMPRESSORA=lp,
                  GOOGLE_ICAL_URLS=f"http://127.0.0.1:{srv.server_port}/a.ics", NO_PROXY="127.0.0.1")
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agente as a
relogio=[datetime(2026,12,28,6,59,tzinfo=a.FUSO)]
a.agora=lambda: relogio[0]
db=a.abrir_banco()
env=[]
a.tg=lambda m,**d: env.append((m,d)) or {}
def fake(**c):
    if "tools" not in c: return [{"type":"text","text":"Primeiro compromisso às 09:30. A conta de luz está atrasada."}]
    T=lambda n,**i:{"type":"tool_use","name":n,"input":i}
    return [{"type":"text","text":"ok"},
      T("adicionar_tarefa",titulo="Levar o carro na oficina",data="2026-12-28",hora="14:00"),
      T("adicionar_tarefa",titulo="Enviar nota fiscal de dezembro",data="2026-12-28",prioridade=True),
      T("adicionar_tarefa",titulo="Pagar conta de luz",data="2026-12-26"),
      T("adicionar_tarefa",titulo="Comprar filamento PETG"),
      T("adicionar_rotina",titulo="Passear com o cachorro",hora="07:30"),
      T("adicionar_rotina",titulo="Tirar o lixo",dias=[0,3]),
      T("adicionar_rotina",titulo="SO TERCA",dias=[1]),
      T("adicionar_tarefa",titulo="ruim",data="2026-13-40"), T("concluir_tarefa",id=999)]
a.claude=fake; a.CHAVE="k"
U=lambda t,c=42:{"message":{"chat":{"id":c},"text":t}}
a.tratar_update(db,U("invasor",7)); assert not env
a.tratar_update(db,U("um monte de coisa")); print(env[-1][1]["text"]); assert env[-1][1]["text"].count("⚠️")==2
a.talvez_imprimir(db); assert os.path.getsize(lp)==0            # 06:59 não imprime
relogio[0]+=timedelta(minutes=1)
os.rename(lp,lp+"x"); a.talvez_imprimir(db); assert "Não consegui imprimir" in env[-1][1]["text"]
n=len(env); a.meta(db,"tentativa",0); a.talvez_imprimir(db); assert len(env)==n  # avisa uma vez
os.rename(lp+"x",lp); a.meta(db,"tentativa",0); a.talvez_imprimir(db)
raw=open(lp,"rb").read(); assert raw.startswith(b"GAP 0,0\r\nSET TEAR OFF\r\nSIZE %d mm," % a.LARGURA_MM) and raw.endswith(b"PRINT 1,1\r\n")
os.truncate(lp,0); a.meta(db,"tentativa",0); a.talvez_imprimir(db); assert os.path.getsize(lp)==0  # uma vez por dia
txt=a.como_texto(a.gerar(db)); print("-----\n"+txt+"\n-----")
assert "SO TERCA" not in txt and "\n09:30 Reuni" in txt and "[ ] 07:30 Passear" in txt and "[ ] 26/12 Pagar" in txt
a.tratar_update(db,{"callback_query":{"id":"1","data":"t3","message":{"message_id":5,"chat":{"id":42}}}})
assert "luz" not in env[-1][1]["text"]
for c in ("/hoje","/rotinas","/add x","/imprimir","/ajuda"): a.tratar_update(db,U(c)); print(env[-1][1]["text"][:60].replace("\n","|"))
def cai(**k): raise a.requests.ConnectionError()
a.claude=cai; a.tratar_update(db,U("algo")); assert "/add" in env[-1][1]["text"]; assert "Primeiro" not in a.como_texto(a.gerar(db))
srv.shutdown(); srv.server_close()
assert "sem atualizar" in a.como_texto(a.gerar(db));

import re
from PIL import Image
a.claude=fake
a.executar(db,"adicionar_tarefa",{"titulo":"Pagar conta de luz","data":"2026-12-26"})
L=a.gerar(db)+[("texto","linha longa %d 🎉"%i) for i in range(40)]
pg=a.desenhar(L); d=a.tspl(pg); pos=len(b"GAP 0,0\r\nSET TEAR OFF\r\n"); ims=[]; W=a.LARGURA_MM; N=W
while pos<len(d):   # decodifica como a impressora faria
    m=re.compile(rb"SIZE %d mm,(\d+) mm\r\nGAP 0,0\r\nDENSITY 8\r\nCLS\r\nBITMAP 0,0,%d,(\d+),0,"%(W,N)).match(d,pos); assert m
    h=int(m[2]); assert h==int(m[1])*8 and h==440,h; b=d[m.end():m.end()+N*h]; ims.append(Image.frombytes("1",(N*8,h),b))
    pos=m.end()+N*h; assert d[pos:pos+13]==b"\r\nPRINT 1,1\r\n"; pos+=13
print("paginas",len(ims)); assert len(ims)>1; ims[0].save(os.environ.get("CUPOM",tmp+"/cupom.png"))
curto=a.desenhar([("texto","oi")]); assert len(curto)==1 and curto[0].height==440
a.imprimir_moldura()
# estado: impressora simulada num pseudoterminal
import pty,tty
m1,s1=pty.openpty(); tty.setraw(s1); tty.setraw(m1); a.IMPRESSORA=os.ttyname(s1)
def resp(c):
    assert os.read(m1,8)==b"\x1b!?"; os.write(m1,c)
for c,n in ((b"\x00","sem erro"),(b"\x02","fim da etiqueta"),(b"\x05","sem papel")):
    th=threading.Thread(target=resp,args=(c,)); th.start(); r=a.descrever_estado(a.estado_impressora()); th.join(); assert n in r,r
def simula(respostas):
    b=b""
    while respostas:
        b+=os.read(m1,65536)
        if b.endswith(b"\x1b!?"): os.write(m1,bytes([respostas.pop(0)])); b=b""
for seq,esp in (([0,0x20,0],"Impresso."),([2],"Não imprimi."),([0,2],"confira")):
    fila=list(seq); th=threading.Thread(target=simula,args=(fila,)); th.start()
    a.tratar_mensagem(db,"/imprimir"); th.join(5); assert not fila and esp in env[-1][1]["text"],(seq,env[-1])
print(env[-1][1]["text"])
assert "não respondeu" in a.descrever_estado(a.estado_impressora(0.2))
print("TUDO OK")
