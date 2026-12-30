/* Cache static offline shell only. API, credentials and media are never intercepted. */
const CACHE="sauti-offline-shell-v1";
const SHELL=["/offline.html","/offline-client.js","/offline-reader.js","/offline-config.js","/manifest.webmanifest","/brand/icon.svg"];
self.addEventListener("install",event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL))));
self.addEventListener("activate",event=>event.waitUntil((async()=>{
  for(const key of await caches.keys())if(key.startsWith("sauti-offline-shell-")&&key!==CACHE)await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener("fetch",event=>{
  const url=new URL(event.request.url);
  if(event.request.method!=="GET"||url.origin!==self.location.origin||url.pathname.startsWith("/api/")||url.pathname.startsWith("/media/"))return;
  if(SHELL.includes(url.pathname)&&!url.search){
    event.respondWith(fetch(event.request).catch(async()=>await caches.match(event.request)||Response.error()));
  }else if(event.request.mode==="navigate"){
    event.respondWith(fetch(event.request).catch(async()=>await caches.match("/offline.html")||Response.error()));
  }
});
self.addEventListener("sync",event=>{
  if(event.tag==="sauti-aggregate-sync")event.waitUntil(self.clients.matchAll({type:"window",includeUncontrolled:false}).then(clients=>{
    // Active authenticated client must explicitly authorize upload; never persist a bearer token in the worker.
    for(const client of clients)client.postMessage({type:"SAUTI_SYNC_AVAILABLE"});
  }));
});
