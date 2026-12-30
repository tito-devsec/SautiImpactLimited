import "fake-indexeddb/auto";
import assert from "node:assert/strict";
import {test} from "node:test";
import {verifyPack,savePack,loadPack,queueAssessment,localQueue,syncAssessments,discardQueue,eatDate} from "../public/offline-client.js";
const b64=x=>Buffer.from(x).toString("base64");
const hash=async x=>Buffer.from(await crypto.subtle.digest("SHA-256",x)).toString("hex");
const target={locale:"sw",audience:"14-17",topic:null};
async function fixture(){
  const key=await crypto.subtle.generateKey("Ed25519",true,["sign","verify"]);
  const pin=await crypto.subtle.exportKey("raw",key.publicKey);
  const future=new Date(Date.now()+86400000*2);
  const expires=eatDate(future);
  const data=Buffer.from(JSON.stringify({...target,expires,cards:[{id:crypto.randomUUID(),title:"Somo",body:"Mfano",audience:"14-17",locale:"sw",topic:"rights",source:"https://example.test",valid_until:expires,media:[]}]}));
  const manifest={locale:target.locale,audience:target.audience,expires,key_id:await hash(pin),sha256:await hash(data),payload:b64(data),signature:b64(await crypto.subtle.sign("Ed25519",key.privateKey,data))};
  return {manifest,pin:b64(pin),future};
}
test("signed packs persist and reject modified, expired or wrong-audience data",async()=>{
  const {manifest,pin,future}=await fixture();
  assert.equal((await savePack(manifest,pin,target)).cards.length,1);
  assert.equal((await loadPack(pin,target)).cards.length,1);
  await assert.rejects(verifyPack({...manifest,payload:b64("tampered")},pin,target));
  await assert.rejects(verifyPack(manifest,pin,{...target,audience:"10-13"}));
  await assert.rejects(verifyPack(manifest,pin,target,future));
  assert.equal(await loadPack(b64(new Uint8Array(32)),target),null);
});
test("offline queue stores only explicit aggregate fields and removes only acknowledgements",async()=>{
  const scope={actor:crypto.randomUUID(),organization:crypto.randomUUID()};
  const other={actor:crypto.randomUUID(),organization:scope.organization};
  const batch={batch:crypto.randomUUID(),topic:"hygiene",phase:"baseline",attempted:20,correct:15,skipped:0,student_name:"must not persist"};
  const first=await queueAssessment(scope,batch);
  const second=await queueAssessment(scope,{...batch,batch:crypto.randomUUID()});
  const third=await queueAssessment(other,{...batch,batch:crypto.randomUUID()});
  assert.equal((await localQueue(scope)).length,2);
  assert.equal("student_name" in (await localQueue(scope))[0].assessment,false);
  const oldFetch=globalThis.fetch;
  globalThis.fetch=async (url,options)=>{
    assert.match(url,new RegExp(scope.organization));
    const sent=JSON.parse(options.body);
    assert.deepEqual(new Set(sent.commands.map(c=>c.key)),new Set([first,second]));
    assert.equal(options.headers.Authorization,"Bearer test-token");
    return new Response(JSON.stringify({acknowledged:[first,third],conflicts:[second],expired:[],server_time:new Date().toISOString()}));
  };
  try{
    await syncAssessments(scope,"test-token");
    const remaining=await localQueue(scope);
    assert.equal(remaining.length,1);
    assert.equal(remaining[0].state,"conflict");
    assert.equal((await localQueue(other)).length,1);
  }finally{globalThis.fetch=oldFetch;await discardQueue(scope);await discardQueue(other);}
});
