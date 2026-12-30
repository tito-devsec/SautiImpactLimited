/** Offline primitives for the eventual PWA. No credentials, SMS details or individual responses in IndexedDB. */
import type { components } from "./api";
type Batch = components["schemas"]["Batch"];
type Manifest = components["schemas"]["Manifest"];
type Card = components["schemas"]["Card"];
type Result = components["schemas"]["Result"];
type Scope = { actor: string; organization: string };
type QueueItem = Scope & { key: string; created_at: string; assessment: Batch; state: "pending" | "conflict" | "expired" };
type Pack = { locale: "sw" | "en"; audience: "10-13" | "14-17" | "18-24"; topic: "rights" | "hygiene" | null; expires: string; cards: Card[] };
const DB = "sauti-offline-v1";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DATE = /^\d{4}-\d{2}-\d{2}$/;
export function eatDate(now = new Date()): string {
  const parts = new Intl.DateTimeFormat("en-CA", {timeZone:"Africa/Dar_es_Salaam",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(now);
  const get = (type:string) => parts.find(p=>p.type===type)?.value;
  return get("year")+"-"+get("month")+"-"+get("day");
}
const bytes = (b64:string): Uint8Array<ArrayBuffer> => Uint8Array.from(atob(b64), x=>x.charCodeAt(0));
const hex = (buffer:ArrayBuffer):string => Array.from(new Uint8Array(buffer), b=>b.toString(16).padStart(2,"0")).join("");
async function sha256(data:BufferSource):Promise<string> { return hex(await crypto.subtle.digest("SHA-256",data)); }

export async function verifyPack(manifest: Manifest, pinnedPublicKey: string, target: Pick<Pack,"locale"|"audience"|"topic">, now = new Date()): Promise<Pack> {
  if (!pinnedPublicKey || manifest.payload.length>2_700_000) throw new Error("pack_unavailable");
  const keyBytes=bytes(pinnedPublicKey);
  if(keyBytes.length!==32 || await sha256(keyBytes)!==manifest.key_id) throw new Error("untrusted_key");
  const raw=bytes(manifest.payload);
  if(await sha256(raw)!==manifest.sha256) throw new Error("digest_mismatch");
  const key=await crypto.subtle.importKey("raw",keyBytes,{name:"Ed25519"},false,["verify"]);
  if(!await crypto.subtle.verify("Ed25519",key,bytes(manifest.signature),raw)) throw new Error("invalid_signature");
  const pack=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(raw)) as Pack;
  if(!DATE.test(pack.expires)||pack.expires!==manifest.expires||pack.expires<=eatDate(now)||
    pack.locale!==manifest.locale||pack.audience!==manifest.audience||pack.locale!==target.locale||
    pack.audience!==target.audience||pack.topic!==target.topic||!Array.isArray(pack.cards)) throw new Error("pack_expired_or_mismatch");
  if(pack.cards.some(card=>card.locale!==pack.locale||card.audience!==pack.audience||card.valid_until<eatDate(now)||
     (pack.topic!==null&&card.topic!==pack.topic)||!Array.isArray(card.media))) throw new Error("invalid_card");
  return pack;
}

function open():Promise<IDBDatabase> {
  return new Promise((resolve,reject)=>{
    const request=indexedDB.open(DB,1);
    request.onupgradeneeded=()=>{
      request.result.createObjectStore("packs",{keyPath:"id"});
      request.result.createObjectStore("queue",{keyPath:"key"});
    };
    request.onsuccess=()=>resolve(request.result);
    request.onerror=()=>reject(request.error);
    request.onblocked=()=>reject(new Error("offline_store_blocked"));
  });
}
async function tx<T>(storeName:"packs"|"queue", mode:IDBTransactionMode, action:(store:IDBObjectStore)=>IDBRequest<T>):Promise<T> {
  const db=await open();
  try {
    return await new Promise((resolve,reject)=>{
      const transaction=db.transaction(storeName,mode);
      const request=action(transaction.objectStore(storeName));
      transaction.oncomplete=()=>resolve(request.result);
      transaction.onabort=()=>reject(transaction.error||new Error("offline_transaction_aborted"));
      transaction.onerror=()=>reject(transaction.error);
    });
  } finally { db.close(); }
}
const packId=(target:Pick<Pack,"locale"|"audience"|"topic">)=>[target.locale,target.audience,target.topic??"all"].join(":");
export async function savePack(manifest:Manifest,pin:string,target:Pick<Pack,"locale"|"audience"|"topic">):Promise<Pack>{
  const pack=await verifyPack(manifest,pin,target);
  await tx("packs","readwrite",s=>s.put({id:packId(target),manifest}));
  return pack;
}
export async function loadPack(pin:string,target:Pick<Pack,"locale"|"audience"|"topic">):Promise<Pack|null>{
  const entry=await tx("packs","readonly",s=>s.get(packId(target)));
  if(!entry)return null;
  try {return await verifyPack(entry.manifest,pin,target);}
  catch { await tx("packs","readwrite",s=>s.delete(packId(target)));return null; }
}
export async function refreshPack(pin:string,target:Pick<Pack,"locale"|"audience"|"topic">):Promise<Pack>{
  const q=new URLSearchParams({audience:target.audience});
  if(target.topic)q.set("topic",target.topic);
  const r=await fetch("/api/v1/packs/"+target.locale+"/manifest?"+q,{credentials:"omit",cache:"no-store",redirect:"error"});
  if(!r.ok)throw new Error("pack_refresh_failed");
  return savePack(await r.json() as Manifest,pin,target);
}

function cleanBatch(b:Batch):Batch{
  if(!UUID.test(b.batch)||!["baseline","post","followup"].includes(b.phase)||
    !["hygiene","access","disposal","rights"].includes(b.topic)||
    ![b.attempted,b.correct,b.skipped].every(n=>Number.isInteger(n)&&n>=0&&n<=1_000_000)||b.correct>b.attempted)
    throw new Error("invalid_aggregate");
  // Construct explicitly, never persist additional fields from form objects.
  return {batch:b.batch,phase:b.phase,topic:b.topic,attempted:b.attempted,correct:b.correct,skipped:b.skipped};
}
export async function queueAssessment(scope:Scope,assessment:Batch):Promise<string>{
  if(!UUID.test(scope.actor)||!UUID.test(scope.organization))throw new Error("invalid_scope");
  const key=crypto.randomUUID();
  const item:QueueItem={actor:scope.actor,organization:scope.organization,key,created_at:new Date().toISOString(),assessment:cleanBatch(assessment),state:"pending"};
  const all=(await tx("queue","readonly",s=>s.getAll())) as QueueItem[];
  if(all.length>=250)throw new Error("offline_queue_full");
  await tx("queue","readwrite",s=>s.add(item));
  return key;
}
export async function localQueue(scope:Scope):Promise<QueueItem[]>{
  return ((await tx("queue","readonly",s=>s.getAll())) as QueueItem[]).filter(x=>x.actor===scope.actor&&x.organization===scope.organization);
}
export async function syncAssessments(scope:Scope,token:string):Promise<Result|null>{
  if(!UUID.test(scope.actor)||!UUID.test(scope.organization)||!token)throw new Error("sign_in_required");
  const entries=(await localQueue(scope)).filter(x=>x.state==="pending").slice(0,25);
  if(!entries.length)return null;
  const r=await fetch("/api/v1/organizations/"+scope.organization+"/sync",{method:"POST",cache:"no-store",credentials:"omit",redirect:"error",headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},body:JSON.stringify({actor:scope.actor,organization:scope.organization,commands:entries.map(x=>({key:x.key,created_at:x.created_at,assessment:x.assessment}))})});
  if(!r.ok)throw new Error("sync_requires_reconciliation");
  const result=await r.json() as Result;
  // Only remove keys actually sent by this session, not arbitrary server response entries.
  const byKey=new Map(entries.map(x=>[x.key,x]));
  for(const key of result.acknowledged)if(byKey.has(key))await tx("queue","readwrite",s=>s.delete(key));
  for(const [state,keys] of [["conflict",result.conflicts],["expired",result.expired]] as const){
    for(const key of keys){const item=byKey.get(key);if(item&&!result.acknowledged.includes(key))await tx("queue","readwrite",s=>s.put({...item,state}));}
  }
  return result;
}
export async function discardQueue(scope:Scope):Promise<void>{
  for(const item of await localQueue(scope))await tx("queue","readwrite",s=>s.delete(item.key));
}
export async function registerOffline():Promise<ServiceWorkerRegistration|null>{
  if(!("serviceWorker" in navigator))return null;
  return navigator.serviceWorker.register("/sw.js",{scope:"/"});
}
export async function requestSyncWakeup():Promise<void>{
  const reg=await navigator.serviceWorker.ready;
  const sync=(reg as ServiceWorkerRegistration&{sync?:{register(tag:string):Promise<void>}}).sync;
  if(sync)await sync.register("sauti-aggregate-sync");
}
export async function verifiedMedia(manifest:Manifest,pin:string,target:Pick<Pack,"locale"|"audience"|"topic">,path:string):Promise<Blob>{
  const pack=await verifyPack(manifest,pin,target);
  const media=pack.cards.flatMap(c=>c.media??[]).find(m=>m.path===path);
  if(!media||!/^\/media\/[a-f0-9-]{36}\.[a-z0-9]{2,4}$/.test(path)||media.size>5_000_000)throw new Error("asset_not_authorized");
  const cache=await caches.open("sauti-reviewed-media-v1");
  const cached=await cache.match(path);
  async function checked(r:Response):Promise<Blob>{const blob=await r.blob();if(blob.size!==media!.size||await sha256(await blob.arrayBuffer())!==media!.sha256)throw new Error("asset_digest_mismatch");return blob;}
  if(cached){try{return await checked(cached);}catch{await cache.delete(path);}}
  const r=await fetch(path,{credentials:"omit",redirect:"error",cache:"no-store"});
  if(!r.ok)throw new Error("asset_unavailable");
  const blob=await checked(r.clone());
  await cache.put(path,r);
  return blob;
}

/** Use only a previously verified, current pack to resolve an offline or online asset. */
export async function loadLessonMedia(pin:string,target:Pick<Pack,"locale"|"audience"|"topic">,path:string):Promise<Blob>{
  const entry=await tx("packs","readonly",s=>s.get(packId(target)));
  if(!entry)throw new Error("pack_unavailable");
  return verifiedMedia(entry.manifest,pin,target,path);
}
