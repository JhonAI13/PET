const CACHE = "pet-relogio-e0-v1";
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
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
});

self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("api.github.com")) return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
});
