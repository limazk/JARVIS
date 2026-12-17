const CACHE='jarvis-shell-v1';
const assets=['/assets/style.css','/assets/app.js','/assets/icon.svg','/assets/manifest.json'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(assets))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('jarvis-shell-')&&k!==CACHE).map(k=>caches.delete(k))))));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method==='GET'&&u.origin===self.location.origin&&assets.includes(u.pathname))e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))});
