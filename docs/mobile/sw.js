// Revalidate only this application's static files. Never cache private data or API requests.
self.addEventListener("install",()=>self.skipWaiting());
self.addEventListener("activate",event=>event.waitUntil(self.clients.claim()));
const files=new Set(["","index.html","style.css","app.mjs","api.mjs","vault.mjs","manifest.webmanifest","logo-pro.svg","logo.svg","logo-shared.svg","icon-192.svg","icon-512.svg","privacy.html","trust.html","terms.html","responsible-ai.html"]);
self.addEventListener("fetch",event=>{
 const request=event.request,url=new URL(request.url),scope=new URL(self.registration.scope);
 if(request.method!=="GET"||url.origin!==scope.origin||!url.pathname.startsWith(scope.pathname)||!files.has(url.pathname.slice(scope.pathname.length)))return;
 event.respondWith(fetch(request,{cache:"no-cache"}));
});
