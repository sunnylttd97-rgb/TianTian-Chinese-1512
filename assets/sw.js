// 天天華語 service worker: lưu sẵn font, biểu tượng, âm thanh để mở nhanh; khi mất mạng thì hiện trang ngoại tuyến.
const V = "tt-v1";
const CORE = ["/offline.html", "/tt.css", "/tt.js", "/bear.svg", "/icon.png", "/fonts/fonts.css", "/ph/style.css", "/manifest.webmanifest"];
self.addEventListener("install", (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
const STATIC = /\/(fonts|ph|icons|audio|exam_img|_next\/static)\/|\.(woff2?|png|svg|mp3|jpg|css|js)$/;
self.addEventListener("fetch", (e) => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/_event") || u.pathname.startsWith("/ping")) return;
  if (r.mode === "navigate") {
    e.respondWith(fetch(r).catch(() => caches.match("/offline.html")));
    return;
  }
  if (STATIC.test(u.pathname)) {
    e.respondWith(caches.open(V).then(async (c) => {
      const hit = await c.match(r);
      const net = fetch(r).then((res) => { if (res.ok && res.type === "basic" && !r.headers.has("range")) c.put(r, res.clone()); return res; }).catch(() => hit);
      return hit || net;
    }));
  }
});
