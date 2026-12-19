const CACHE="winpulse-shell-v156";
const SHELL=["./","./index.html","./styles.css","./app.js","./nav-stats.js","./generator-worker.js","./data-source.js","./manifest.webmanifest","./icon.svg","./icons/icon-192.png","./icons/icon-512.png","./icons/maskable-512.png","./icons/apple-touch-icon.png"];
self.addEventListener("install",event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener("activate",event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",event=>{
 const request=event.request,url=new URL(request.url);
 // Dati letti da GitHub (vedi data-source.js): stessa regola dei dati locali, così restano disponibili anche offline.
 const isRawData=url.origin==="https://raw.githubusercontent.com"&&url.pathname.startsWith("/ciro988/analisi-quote-app/");
 if(request.method!=="GET"||(url.origin!==self.location.origin&&!isRawData))return;
 if(url.pathname.startsWith("/api/")){event.respondWith(fetch(request,{cache:"no-store"}));return;}
 const isData=isRawData||/\/data\//.test(url.pathname);
 if(isData){
  event.respondWith(fetch(request).then(response=>{if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(request,copy))}return response}).catch(()=>caches.match(request).then(hit=>hit||new Response("Dati non disponibili offline",{status:503,headers:{"Content-Type":"text/plain; charset=utf-8"}}))));
  return;
 }
 if(request.mode==="navigate"){
  const isShell=url.pathname==="/"||url.pathname.endsWith("/index.html");
  event.respondWith(fetch(request,{cache:"no-cache"}).then(response=>{if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(isShell?"./index.html":request,copy))}return response}).catch(()=>caches.match(isShell?"./index.html":request).then(hit=>hit||caches.match("./index.html"))));
  return;
 }
 const coreAsset=url.pathname.endsWith(".mjs")||url.pathname.endsWith("/app.js")||url.pathname.endsWith("/nav-stats.js")||url.pathname.endsWith("/generator-worker.js")||url.pathname.endsWith("/styles.css")||url.pathname.endsWith("/manifest.webmanifest");
 // File con versione nell'indirizzo (es. app.js?v=...): non cambiano mai, si aprono subito dalla memoria del telefono.
 if(coreAsset&&url.searchParams.has("v")){
  event.respondWith(caches.match(request).then(hit=>hit||fetch(request).then(response=>{if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(request,copy))}return response})));
  return;
 }
 if(coreAsset){
  event.respondWith(fetch(request,{cache:"no-cache"}).then(response=>{if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(request,copy))}return response}).catch(()=>caches.match(request)));
  return;
 }
 event.respondWith(caches.match(request).then(hit=>hit||fetch(request).then(response=>{if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(request,copy))}return response})));
});
// Web push: payload-less pings; the text comes from /api/push?latest=1
self.addEventListener("push",event=>{event.waitUntil(fetch("/api/push?latest=1",{cache:"no-store"}).then(r=>r.json()).catch(()=>({title:"WINPULSE",body:"Ci sono novità sul sito.",url:"/"})).then(m=>self.registration.showNotification(m.title||"WINPULSE",{body:m.body||"",icon:"./icons/icon-192.png",badge:"./icons/icon-192.png",data:{url:m.url||"/"},tag:"winpulse"})))});
self.addEventListener("notificationclick",event=>{event.notification.close();const url=event.notification.data?.url||"/";event.waitUntil(self.clients.matchAll({type:"window",includeUncontrolled:true}).then(list=>{for(const c of list){if("focus" in c){c.navigate(url);return c.focus()}}return self.clients.openWindow(url)}))});
