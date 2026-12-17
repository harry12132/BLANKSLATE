import * as THREE from "three";
import {OrbitControls} from "three/addons/controls/OrbitControls.js";
import {connectEvents,getEvents,getWorld,getAgentStatus,getAgentMemories} from "./api";
import type {Agent,WorldEvent,WorldState} from "./types";
import "./style.css";

const root=document.querySelector<HTMLDivElement>("#scene")!;
const scene=new THREE.Scene();scene.background=new THREE.Color("#0b120f");scene.fog=new THREE.FogExp2("#0b120f",.00022);
const camera=new THREE.PerspectiveCamera(52,1,.1,18000);camera.position.set(280,260,340);
const renderer=new THREE.WebGLRenderer({antialias:true,powerPreference:"high-performance"});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;root.appendChild(renderer.domElement);
const controls=new OrbitControls(camera,renderer.domElement);controls.target.set(0,0,0);controls.enableDamping=true;controls.dampingFactor=.06;controls.maxPolarAngle=Math.PI*.49;controls.minDistance=35;controls.maxDistance=9000;controls.screenSpacePanning=true;
scene.add(new THREE.HemisphereLight("#dce9dc","#26372d",1.5));const sun=new THREE.DirectionalLight("#f2f1dc",2.1);sun.position.set(-900,1500,700);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.camera.left=-1800;sun.shadow.camera.right=1800;sun.shadow.camera.top=1800;sun.shadow.camera.bottom=-1800;scene.add(sun);
const size=10000;const geo=new THREE.PlaneGeometry(size,size,180,180);geo.rotateX(-Math.PI/2);const pos=geo.attributes.position;for(let i=0;i<pos.count;i++){const x=pos.getX(i),z=pos.getZ(i);pos.setY(i,Math.sin(x*.0008)*Math.cos(z*.00065)*5+Math.sin(x*.0031+z*.0017)*Math.cos(z*.0024)*1.2);}geo.computeVertexNormals();const ground=new THREE.Mesh(geo,new THREE.MeshStandardMaterial({color:"#27382d",roughness:.98}));ground.receiveShadow=true;scene.add(ground);
const grid=new THREE.GridHelper(size,100,"#405347","#26382d");(grid.material as THREE.Material).transparent=true;(grid.material as THREE.Material).opacity=.23;grid.position.y=.6;scene.add(grid);
const edge=new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(size,.5,size)),new THREE.LineBasicMaterial({color:"#91ad7e",transparent:true,opacity:.65}));edge.position.y=.3;scene.add(edge);
const origin=new THREE.Group();const ring=new THREE.Mesh(new THREE.RingGeometry(8,10,48),new THREE.MeshBasicMaterial({color:"#d6f48b",side:THREE.DoubleSide}));ring.rotation.x=-Math.PI/2;ring.position.y=2;origin.add(ring);const dot=new THREE.Mesh(new THREE.SphereGeometry(3,16,12),new THREE.MeshBasicMaterial({color:"#d6f48b"}));dot.position.y=2;origin.add(dot);scene.add(origin);
const agentGroup=new THREE.Group();scene.add(agentGroup);
const buildingGroup=new THREE.Group();scene.add(buildingGroup);const buildingMeshes=new Map<string,THREE.Group>();
function syncBuildings(items:WorldState["buildings"]):void{
 const ids=new Set(items.map(b=>b.id));
 for(const [id,mesh] of buildingMeshes){if(!ids.has(id)){buildingGroup.remove(mesh);buildingMeshes.delete(id);}}
 for(const b of items){if(buildingMeshes.has(b.id))continue;
  const g=new THREE.Group();g.position.set(b.x,0,b.z);
  const material=new THREE.MeshStandardMaterial({color:b.kind==="workshop"?"#8c7352":"#9b8060",roughness:.92});
  const base=new THREE.Mesh(new THREE.BoxGeometry(b.kind==="workshop"?24:18,b.kind==="workshop"?12:9,b.kind==="workshop"?20:16),material);
  base.position.y=b.kind==="workshop"?6:4.5;base.castShadow=true;base.receiveShadow=true;g.add(base);
  const roof=new THREE.Mesh(new THREE.ConeGeometry(b.kind==="workshop"?19:15,b.kind==="workshop"?9:8,4),new THREE.MeshStandardMaterial({color:"#51483b",roughness:1}));
  roof.position.y=b.kind==="workshop"?16.5:13;roof.rotation.y=Math.PI/4;roof.castShadow=true;g.add(roof);
  g.userData.buildingId=b.id;buildingGroup.add(g);buildingMeshes.set(b.id,g);
 }
 document.querySelector("#building-count")!.textContent=String(items.length);
}
const meshes=new Map<string,THREE.Group>();const raycaster=new THREE.Raycaster();const pointer=new THREE.Vector2();let agents:Agent[]=[];let selected:string|null=null;let state:WorldState|null=null;const keys=new Set<string>();
function labelSprite(name:string):THREE.Sprite{const c=document.createElement("canvas");c.width=320;c.height=64;const x=c.getContext("2d")!;x.fillStyle="rgba(8,13,10,.82)";x.beginPath();x.roundRect(0,0,320,64,10);x.fill();x.font="600 25px Manrope,sans-serif";x.fillStyle="#e5ecdf";x.textAlign="center";x.textBaseline="middle";x.fillText(name,160,33,290);const texture=new THREE.CanvasTexture(c);const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:texture,transparent:true,depthWrite:false}));sprite.scale.set(48,9.6,1);return sprite;}
function makeAgent(a:Agent):THREE.Group{const g=new THREE.Group();g.position.set(a.x,0,a.z);const body=new THREE.Mesh(new THREE.CapsuleGeometry(4.2,7,4,8),new THREE.MeshStandardMaterial({color:a.color,roughness:.7}));body.position.y=8.5;body.castShadow=true;body.userData.agentId=a.id;g.add(body);const head=new THREE.Mesh(new THREE.SphereGeometry(3.4,12,10),new THREE.MeshStandardMaterial({color:"#d7d4c4"}));head.position.y=16.5;head.userData.agentId=a.id;g.add(head);const marker=new THREE.Mesh(new THREE.RingGeometry(7,8,32),new THREE.MeshBasicMaterial({color:a.color,side:THREE.DoubleSide}));marker.rotation.x=-Math.PI/2;marker.position.y=.5;marker.userData.agentId=a.id;g.add(marker);const label=labelSprite(a.name);label.position.set(0,28,0);g.add(label);g.userData.agentId=a.id;return g;}
function syncAgents(next:Agent[]):void{agents=next;const ids=new Set(next.map(a=>a.id));for(const [id,m] of meshes){if(!ids.has(id)){agentGroup.remove(m);meshes.delete(id);}}for(const a of next){let m=meshes.get(a.id);if(!m){m=makeAgent(a);meshes.set(a.id,m);agentGroup.add(m);}else m.position.set(a.x,0,a.z);}document.querySelector("#population")!.textContent=String(next.length);document.querySelector("#inhabitant-count")!.textContent=String(next.length).padStart(2,"0");renderList();}
function renderList():void{const list=document.querySelector<HTMLDivElement>("#inhabitant-list")!;list.replaceChildren();for(const a of agents){const b=document.createElement("button");b.className="inhabitant-row"+(a.id===selected?" selected":"");b.innerHTML='<span class="inhabitant-dot"></span><span class="inhabitant-name"></span><span class="inhabitant-cash"></span>';const dot=b.querySelector<HTMLElement>(".inhabitant-dot")!;dot.style.setProperty("--agent-color",a.color);b.querySelector(".inhabitant-name")!.textContent=a.name;b.querySelector(".inhabitant-cash")!.textContent=a.balance.toFixed(0)+" cr";b.addEventListener("click",()=>selectAgent(a.id,true));list.append(b);}}
function selectAgent(id:string,focus:boolean):void{const a=agents.find(x=>x.id===id);if(!a)return;selected=id;document.querySelector("#inspector-empty")!.setAttribute("hidden","");document.querySelector("#inspector-content")!.removeAttribute("hidden");document.querySelector("#agent-avatar")!.textContent=a.name.slice(0,1).toUpperCase();(document.querySelector("#agent-avatar") as HTMLElement).style.setProperty("--agent-color",a.color);document.querySelector("#agent-name")!.textContent=a.name;document.querySelector("#agent-id")!.textContent="INHABITANT / "+a.id.slice(0,8).toUpperCase();document.querySelector("#agent-personality")!.textContent=a.personality;document.querySelector("#agent-balance")!.textContent=a.balance.toFixed(2)+" cr";document.querySelector("#agent-land")!.textContent="0 parcels";document.querySelector("#agent-location")!.textContent=Math.round(a.x)+" / "+Math.round(a.z)+" m";document.querySelector("#agent-created")!.textContent=new Date(a.created_at).toLocaleDateString();for(const [key,m] of meshes){const mat=(m.children[0] as THREE.Mesh).material as THREE.MeshStandardMaterial;mat.emissive.set(key===id?"#31492a":"#000000");}renderList();if(focus){const target=new THREE.Vector3(a.x,0,a.z),offset=camera.position.clone().sub(controls.target);controls.target.copy(target);camera.position.copy(target.clone().add(offset));}}
function renderEvents(events:WorldEvent[]):void{const list=document.querySelector<HTMLDivElement>("#event-list")!;list.replaceChildren();if(!events.length){list.innerHTML='<p class="muted">No recorded events.</p>';return;}for(const e of [...events].reverse().slice(0,18)){const row=document.createElement("div");row.className="event-row";const time=document.createElement("time");time.textContent=new Date(e.created_at).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"});const text=document.createElement("span");text.textContent=e.summary;row.append(time,text);list.append(row);}}
function resize():void{const w=root.clientWidth,h=root.clientHeight;if(!w||!h)return;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h);}new ResizeObserver(resize).observe(root);resize();
function setCamera(mode:"free"|"top"|"home"):void{if(mode==="top"){camera.position.set(0,3200,.01);controls.target.set(0,0,0);}else{camera.position.set(1050,920,1250);controls.target.set(0,0,0);}controls.update();document.querySelectorAll(".rail-button").forEach(x=>x.classList.remove("active"));document.querySelector(mode==="free"?"#free-camera":mode==="top"?"#top-camera":"#home-camera")!.classList.add("active");}
document.querySelector("#free-camera")!.addEventListener("click",()=>setCamera("free"));document.querySelector("#top-camera")!.addEventListener("click",()=>setCamera("top"));document.querySelector("#home-camera")!.addEventListener("click",()=>setCamera("home"));
window.addEventListener("keydown",e=>{if(["INPUT","TEXTAREA"].includes((e.target as HTMLElement).tagName))return;keys.add(e.key.toLowerCase());if(e.key.toLowerCase()==="f")setCamera("free");if(e.key.toLowerCase()==="t")setCamera("top");if(e.key.toLowerCase()==="h")setCamera("home");});window.addEventListener("keyup",e=>keys.delete(e.key.toLowerCase()));
renderer.domElement.addEventListener("pointerdown",e=>{const r=renderer.domElement.getBoundingClientRect();pointer.x=((e.clientX-r.left)/r.width)*2-1;pointer.y=-((e.clientY-r.top)/r.height)*2+1;raycaster.setFromCamera(pointer,camera);const hit=raycaster.intersectObjects(agentGroup.children,true);const id=hit[0]?.object.userData.agentId as string|undefined;if(id)selectAgent(id,false);});
const clock=new THREE.Clock();function animate():void{requestAnimationFrame(animate);const dt=Math.min(clock.getDelta(),.05);if(keys.size){const speed=keys.has("shift")?480:150,dir=new THREE.Vector3();camera.getWorldDirection(dir);const right=new THREE.Vector3().crossVectors(dir,camera.up).normalize();if(keys.has("w"))camera.position.addScaledVector(dir,speed*dt);if(keys.has("s"))camera.position.addScaledVector(dir,-speed*dt);if(keys.has("a"))camera.position.addScaledVector(right,-speed*dt);if(keys.has("d"))camera.position.addScaledVector(right,speed*dt);if(keys.has("q"))camera.position.y-=speed*dt;if(keys.has("e"))camera.position.y+=speed*dt;}controls.update();renderer.render(scene,camera);}animate();
function updateClock():void{const s=Math.floor(performance.now()/1000),h=String(Math.floor(s/3600)).padStart(2,"0"),m=String(Math.floor(s/60)%60).padStart(2,"0"),sec=String(s%60).padStart(2,"0");document.querySelector("#world-clock")!.textContent="WORLD "+h+":"+m+":"+sec;}setInterval(updateClock,1000);

async function updateAgentMind():Promise<void>{
 try{
  const [mind,memories]=await Promise.all([getAgentStatus(),getAgentMemories()]);
  const state=document.querySelector<HTMLElement>("#agent-state")!;
  state.textContent=mind.active?"ACTIVE":"WAITING";
  state.classList.toggle("mind-active",mind.active);
  document.querySelector("#agent-mode")!.textContent=mind.mode==="model"?"MODEL / "+(mind.model??"CONNECTED"):"INTRINSIC POLICY";
  document.querySelector("#agent-decisions")!.textContent=String(mind.decisions??0)+" DECISIONS";
  document.querySelector("#agent-goal")!.textContent=mind.goal??mind.reason??"Waiting for inhabitant";
  document.querySelector("#agent-thought")!.textContent=mind.last_thought??"No decision recorded yet.";
  const list=document.querySelector<HTMLDivElement>("#agent-memories")!;
  list.replaceChildren();
  for(const memory of memories.slice(-3).reverse()){
   const item=document.createElement("p");
   item.textContent=memory.content;
   list.append(item);
  }
  if(!memories.length){const empty=document.createElement("p");empty.className="muted";empty.textContent="No experiences recorded yet.";list.append(empty);}
 }catch(error){document.querySelector("#agent-state")!.textContent="OFFLINE";console.error(error);}
}

async function boot():Promise<void>{try{state=await getWorld();syncAgents(state.agents);syncBuildings(state.buildings??[]);void updateAgentMind();renderEvents(await getEvents());document.querySelector("#connection")!.textContent="API CONNECTED";document.querySelector(".top-status")!.classList.add("online");document.querySelector("#scene-loading")!.textContent="WORLD READY";setTimeout(()=>document.querySelector("#scene-loading")?.classList.add("hidden"),700);}catch(error){document.querySelector("#connection")!.textContent="API OFFLINE";document.querySelector("#scene-loading")!.textContent="START THE WORLD API TO LOAD INHABITANTS";console.error(error);}}void boot();
const mindRefresh=setInterval(()=>void updateAgentMind(),4000);
const worldRefresh=setInterval(async()=>{try{const latest=await getWorld();syncAgents(latest.agents);syncBuildings(latest.buildings??[]);}catch(error){console.error(error);}},5000);
const socket=connectEvents(e=>{document.querySelector("#event-list .muted")?.remove();const list=document.querySelector<HTMLDivElement>("#event-list")!;const row=document.createElement("div");row.className="event-row";const time=document.createElement("time");time.textContent=new Date(e.created_at).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"});const text=document.createElement("span");text.textContent=e.summary;row.append(time,text);list.prepend(row);while(list.children.length>18)list.lastElementChild?.remove();},online=>{document.querySelector("#connection")!.textContent=online?"LIVE CONNECTION":"RECONNECTING";document.querySelector(".top-status")!.classList.toggle("online",online);});window.addEventListener("beforeunload",()=>{socket.close();clearInterval(mindRefresh);clearInterval(worldRefresh);});
