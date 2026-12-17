from __future__ import annotations
import asyncio, json, os, sqlite3, uuid
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from agent_engine import AgentEngine

ROOT=Path(__file__).resolve().parent
DB_PATH=Path(os.getenv("BLANKSLATE_DB",ROOT/"data"/"world.sqlite3"))
WORLD_WIDTH=WORLD_DEPTH=10000
COLORS=["#c7df91","#d7a879","#88b6c8","#c69bcf","#d6c979","#83b9a0","#d58e8e","#a4a4d6"]
STARTERS=[
("Mira Sol","Patient, observant and inclined to listen before acting.",-34,18),
("Theo Vale","Curious and experimental; drawn to unfamiliar problems.",26,-21),
("Ari Chen","Practical, careful with resources and attentive to detail.",12,34),
("Noor Ellis","Sociable, expressive and interested in other perspectives.",-19,-29),
("Jules Rowan","Independent-minded, inventive and comfortable with uncertainty.",43,9),
("Samira West","Analytical and deliberate; prefers evidence over assumption.",-47,-8),
("Kit Morgan","Playful, adaptable and quick to explore new possibilities.",8,-48),
("Emil Park","Methodical, cooperative and interested in how systems fit together.",-8,49)]
def now()->str:return datetime.now(timezone.utc).isoformat()
def connect()->sqlite3.Connection:
 DB_PATH.parent.mkdir(parents=True,exist_ok=True);db=sqlite3.connect(DB_PATH,timeout=15);db.row_factory=sqlite3.Row;db.execute("PRAGMA journal_mode=WAL");db.execute("PRAGMA foreign_keys=ON");return db
@contextmanager
def session():
 db=connect()
 try:
  yield db
  db.commit()
 except Exception:
  db.rollback()
  raise
 finally:
  db.close()
def init_db()->None:
 with session() as db:
  db.executescript("""
  CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY,name TEXT NOT NULL,personality TEXT NOT NULL,color TEXT NOT NULL,x REAL NOT NULL,z REAL NOT NULL,balance REAL NOT NULL DEFAULT 100,created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT NOT NULL,summary TEXT NOT NULL,detail TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL);
  CREATE TABLE IF NOT EXISTS parcels(id TEXT PRIMARY KEY,x REAL NOT NULL,z REAL NOT NULL,width REAL NOT NULL,depth REAL NOT NULL,owner_id TEXT,asking_price REAL,FOREIGN KEY(owner_id) REFERENCES agents(id));
  CREATE TABLE IF NOT EXISTS transactions(id TEXT PRIMARY KEY,from_agent TEXT NOT NULL,to_agent TEXT NOT NULL,amount REAL NOT NULL CHECK(amount>0),note TEXT NOT NULL,created_at TEXT NOT NULL,FOREIGN KEY(from_agent) REFERENCES agents(id),FOREIGN KEY(to_agent) REFERENCES agents(id));
  """)
  if db.execute("SELECT COUNT(*) FROM agents").fetchone()[0]==0:
   for i,(name,personality,x,z) in enumerate(STARTERS):db.execute("INSERT INTO agents VALUES(?,?,?,?,?,?,?,?)",(f"resident-{i+1:03d}",name,personality,COLORS[i],x,z,100.0,now()))
   db.execute("INSERT INTO events(kind,summary,detail,created_at) VALUES(?,?,?,?)",("world","The first eight inhabitants entered the world.",json.dumps({"population":8}),now()))
  if db.execute("SELECT COUNT(*) FROM parcels").fetchone()[0]==0:
   for ix in range(10):
    for iz in range(10):db.execute("INSERT INTO parcels VALUES(?,?,?,?,?,NULL,NULL)",(f"parcel-{ix:02d}-{iz:02d}",-4500+ix*1000,-4500+iz*1000,1000,1000))
class TransferRequest(BaseModel):
 from_agent:str;to_agent:str;amount:float=Field(gt=0,le=1000000);note:str=Field(min_length=1,max_length=240)
class AgentCreate(BaseModel):
 name:str=Field(min_length=2,max_length=48);personality:str=Field(min_length=8,max_length=500)
class AgentMove(BaseModel):
 x:float=Field(ge=-5000,le=5000);z:float=Field(ge=-5000,le=5000)
class Hub:
 def __init__(self)->None:self.clients:set[WebSocket]=set()
 async def broadcast(self,event:dict[str,Any])->None:
  stale=[]
  for client in self.clients:
   try:await client.send_json(event)
   except Exception:stale.append(client)
  for client in stale:self.clients.discard(client)
hub=Hub()
engine=AgentEngine(DB_PATH,hub.broadcast,interval=float(os.getenv('BLANKSLATE_AGENT_INTERVAL','8')))
def add_event(kind:str,summary:str,detail:dict[str,Any]|None=None)->dict[str,Any]:
 created=now()
 with connect() as db:cur=db.execute("INSERT INTO events(kind,summary,detail,created_at) VALUES(?,?,?,?)",(kind,summary,json.dumps(detail or {}),created));eid=cur.lastrowid
 return {"id":eid,"kind":kind,"summary":summary,"detail":detail or {},"created_at":created}
@asynccontextmanager
async def lifespan(_:FastAPI):
 init_db();engine.initialize();worker=asyncio.create_task(engine.run())
 try:yield
 finally:worker.cancel();await asyncio.gather(worker,return_exceptions=True)
app=FastAPI(title="BLANKSLATE World API",version="0.2.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("BLANKSLATE_CORS","http://localhost:5173,http://127.0.0.1:5173").split(","),allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Content-Type"])
@app.get("/health")
def health()->dict[str,str]:return {"status":"ok","service":"blankslate-world-api"}
@app.get("/api/world")
def world()->dict[str,Any]:
 with connect() as db:
  agents=[dict(r) for r in db.execute("SELECT * FROM agents ORDER BY created_at").fetchall()]
  parcels=[dict(r) for r in db.execute("SELECT * FROM parcels ORDER BY id").fetchall()]
  transactions=db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
  buildings=[dict(r) for r in db.execute("SELECT * FROM buildings ORDER BY created_at").fetchall()] if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='buildings'").fetchone() else []
  inventions=[dict(r) for r in db.execute("SELECT * FROM inventions ORDER BY created_at").fetchall()] if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='inventions'").fetchone() else []
 return {"world":{"name":"The Beginning","width":WORLD_WIDTH,"depth":WORLD_DEPTH,"currency":"Credits","tick":0},"agents":agents,"parcels":parcels,"buildings":buildings,"inventions":inventions,"stats":{"population":len(agents),"buildings":len(buildings),"transactions":transactions}}
@app.get("/api/events")
def events(limit:int=30)->list[dict[str,Any]]:
 with connect() as db:rows=db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?",(min(max(limit,1),100),)).fetchall()
 result=[]
 for row in reversed(rows):
  item=dict(row);item["detail"]=json.loads(item["detail"]);result.append(item)
 return result
@app.post("/api/agents",status_code=201)
async def create_agent(payload:AgentCreate)->dict[str,Any]:
 aid="resident-"+uuid.uuid4().hex[:10];color=COLORS[sum(map(ord,aid))%len(COLORS)];created=now()
 with connect() as db:db.execute("INSERT INTO agents VALUES(?,?,?,?,0,0,100,?)",(aid,payload.name,payload.personality,color,created))
 event=add_event("arrival",payload.name+" joined the world.",{"agent_id":aid});await hub.broadcast(event)
 return {"id":aid,"name":payload.name,"personality":payload.personality,"color":color,"x":0,"z":0,"balance":100,"created_at":created}
@app.post("/api/agents/{agent_id}/move")
async def move_agent(agent_id:str,payload:AgentMove)->dict[str,bool]:
 with connect() as db:
  cur=db.execute("UPDATE agents SET x=?,z=? WHERE id=?",(payload.x,payload.z,agent_id))
  if cur.rowcount==0:raise HTTPException(404,"Inhabitant not found")
 event=add_event("movement","An inhabitant changed location.",{"agent_id":agent_id,"x":payload.x,"z":payload.z});await hub.broadcast(event);return {"ok":True}
@app.post("/api/transactions")
async def transfer(payload:TransferRequest)->dict[str,Any]:
 if payload.from_agent==payload.to_agent:raise HTTPException(400,"A transfer needs two different inhabitants")
 with connect() as db:
  try:
   db.execute("BEGIN IMMEDIATE");sender=db.execute("SELECT balance,name FROM agents WHERE id=?",(payload.from_agent,)).fetchone();receiver=db.execute("SELECT balance,name FROM agents WHERE id=?",(payload.to_agent,)).fetchone()
   if sender is None or receiver is None:raise HTTPException(404,"Both inhabitants must exist")
   if sender["balance"]<payload.amount:raise HTTPException(409,"Insufficient funds")
   db.execute("UPDATE agents SET balance=balance-? WHERE id=?",(payload.amount,payload.from_agent));db.execute("UPDATE agents SET balance=balance+? WHERE id=?",(payload.amount,payload.to_agent))
   txid=uuid.uuid4().hex;created=now();summary=f'{sender["name"]} paid {receiver["name"]} {payload.amount:.2f} credits.'
   db.execute("INSERT INTO transactions VALUES(?,?,?,?,?,?)",(txid,payload.from_agent,payload.to_agent,payload.amount,payload.note,created))
   db.execute("INSERT INTO events(kind,summary,detail,created_at) VALUES(?,?,?,?)",("transaction",summary,json.dumps({"transaction_id":txid,"amount":payload.amount,"note":payload.note}),created))
  except Exception:db.rollback();raise
 await hub.broadcast({"id":txid,"kind":"transaction","summary":summary,"detail":{"amount":payload.amount,"note":payload.note},"created_at":created});return {"ok":True,"transaction_id":txid,"created_at":created}
@app.websocket("/ws")
async def websocket_endpoint(ws:WebSocket)->None:
 await ws.accept();hub.clients.add(ws)
 try:
  await ws.send_json({"kind":"connected","summary":"Live world feed connected.","created_at":now(),"detail":{}})
  while True:await ws.receive_text()
 except WebSocketDisconnect:hub.clients.discard(ws)


@app.get('/api/agent/status')
def agent_status()->dict[str,Any]:
 return engine.status()

@app.get('/api/agent/memories')
def agent_memories(limit:int=30)->list[dict[str,Any]]:
 return engine.memories(limit)

@app.post('/api/agent/tick')
async def agent_tick()->dict[str,Any]:
 event=await engine.tick()
 if event is None:raise HTTPException(503,'The first inhabitant is not initialised')
 return event
