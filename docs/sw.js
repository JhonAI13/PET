const CACHE = "pet-relogio-e0-v2";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./css/style.css",
  "./js/heatshrink.js",
  "./js/storage.js",
  "./js/dsl_compiler.js",
  "./js/motor_executor.js",
  "./js/esp32_visualizer.js",
  "./js/github_jump.js",
  "./js/app.js",
  "./wasm/alma_core.wasm"
];

self.addEventListener("install", (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("api.github.com")) return;
  // Network-first: garante atualizacao imediata do GitHub Pages sem apagar localStorage
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      })
      .catch(() => caches.match(e.request))
  );
});
