import type {AgentMemory,AgentMindStatus,WorldEvent,WorldState} from "./types";
const API=import.meta.env.VITE_API_URL??"";
export async function getWorld():Promise<WorldState>{const r=await fetch(API+"/api/world");if(!r.ok)throw new Error("World API returned "+r.status);return r.json() as Promise<WorldState>;}
export async function getEvents():Promise<WorldEvent[]>{const r=await fetch(API+"/api/events?limit=30");if(!r.ok)throw new Error("Could not load world events");return r.json() as Promise<WorldEvent[]>;}
export function connectEvents(onEvent:(e:WorldEvent)=>void,onStatus:(online:boolean)=>void):WebSocket{const base=API?new URL(API):new URL(window.location.href);base.protocol=base.protocol==="https:"?"wss:":"ws:";base.pathname="/ws";base.search="";const ws=new WebSocket(base);ws.addEventListener("open",()=>{onStatus(true);ws.send("subscribe");});ws.addEventListener("close",()=>onStatus(false));ws.addEventListener("error",()=>onStatus(false));ws.addEventListener("message",m=>{try{onEvent(JSON.parse(m.data) as WorldEvent);}catch{/* Ignore malformed frames. */}});return ws;}

export async function getAgentStatus():Promise<AgentMindStatus>{const r=await fetch(API+"/api/agent/status");if(!r.ok)throw new Error("Could not load agent status");return r.json() as Promise<AgentMindStatus>;}
export async function getAgentMemories():Promise<AgentMemory[]>{const r=await fetch(API+"/api/agent/memories?limit=5");if(!r.ok)throw new Error("Could not load agent memories");return r.json() as Promise<AgentMemory[]>;}
