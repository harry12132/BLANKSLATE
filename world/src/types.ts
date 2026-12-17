export interface Agent { id:string; name:string; personality:string; color:string; x:number; z:number; balance:number; created_at:string; }
export interface Building { id:string; owner_id:string; kind:string; name:string; x:number; z:number; created_at:string; }
export interface Invention { id:number; agent_id:string; name:string; description:string; created_at:string; }
export interface WorldState { world:{name:string;width:number;depth:number;currency:string;tick:number}; agents:Agent[]; buildings:Building[]; inventions:Invention[]; parcels:unknown[]; stats:{population:number;buildings:number;transactions:number}; }
export interface WorldEvent { id:number; kind:string; summary:string; created_at:string; detail:Record<string,unknown>; }
export interface AgentMindStatus { active:boolean; agent_id?:string; name?:string; position?:{x:number;z:number}; goal?:string; mood?:string; decisions?:number; last_action?:string; last_thought?:string; last_seen?:string; mode?:string; model?:string|null; interval_seconds?:number; reason?:string; }
export interface AgentMemory { kind:string; content:string; created_at:string; }
