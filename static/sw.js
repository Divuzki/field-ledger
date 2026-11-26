const CACHE='inspection-shell-v1';
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(['/','/app.js'])).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||!['/','/app.js'].includes(new URL(e.request.url).pathname))return;
  e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)));
});
