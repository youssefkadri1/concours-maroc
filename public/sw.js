"use strict";
/* Concours Maroc — Service Worker
   - هيكل الموقع: cache-first مع تحديث في الخلفية
   - jobs.json و data-status.json: network-first مع fallback للكاش (يعمل دون اتصال
     ويعرض الواجهة تاريخ آخر تحديث من داخل الملف نفسه) */
const VERSION = "cm-v5";
const SHELL_CACHE = VERSION + "-shell";
const DATA_CACHE = VERSION + "-data";
const SHELL = [
  "/",
  "/index.html",
  "/assets/css/app.css",
  "/assets/js/app.js",
  "/assets/js/config.js",
  "/assets/css/academy-tools.css",
  "/assets/js/questions.js",
  "/assets/js/academy.js",
  "/assets/js/tools.js",
  "/academy/",
  "/academy/sante/",
  "/assets/css/sante.css",
  "/assets/js/sante-questions.js",
  "/assets/js/sante.js",
  "/academy/mef/",
  "/academy/interieur/",
  "/academy/justice/",
  "/assets/js/sector-tests.js",
  "/assets/js/mef-questions.js",
  "/assets/js/interieur-questions.js",
  "/assets/js/justice-questions.js",
  "/tools/",
  "/assets/img/logo.svg",
  "/favicon.svg",
  "/manifest.webmanifest",
  "/about/",
  "/privacy/",
  "/terms/",
  "/contact/",
  "/assets/css/guides.css",
  "/assets/js/guides.js",
  "/calendar/",
  "/guides/",
  "/guides/education/",
  "/guides/sante/",
  "/guides/justice/",
  "/guides/securite-defense/",
  "/guides/finances-douane/",
  "/guides/collectivites/",
  "/guides/administrateurs/",
  "/guides/techniciens/",
  "/archive/",
  "/data-archive.json"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => cache.addAll(SHELL))
      .catch(() => { /* بعض الملفات قد لا توجد بعد؛ لا نعطّل التثبيت */ })
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") self.skipWaiting();
});

function isDataRequest(url) {
  return url.pathname === "/jobs.json" || url.pathname === "/data-status.json" || url.pathname === "/data-archive.json";
}

async function networkFirst(request) {
  const cache = await caches.open(DATA_CACHE);
  try {
    const response = await fetch(request);
    if (response && response.ok) cache.put(request, response.clone());
    return response;
  } catch (err) {
    const cached = await cache.match(request);
    if (cached) return cached;
    throw err;
  }
}

async function shellFirst(request) {
  const cache = await caches.open(SHELL_CACHE);
  const cached = await cache.match(request, { ignoreSearch: true });
  const network = fetch(request).then((response) => {
    if (response && response.ok) cache.put(request, response.clone());
    return response;
  }).catch(() => null);
  if (cached) {
    network.catch(() => {});
    return cached;
  }
  const response = await network;
  if (response) return response;
  if (request.mode === "navigate") {
    const fallback = await cache.match("/index.html");
    if (fallback) return fallback;
  }
  throw new Error("offline");
}

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== self.location.origin) return;
  if (isDataRequest(url)) {
    event.respondWith(networkFirst(event.request));
  } else {
    event.respondWith(shellFirst(event.request));
  }
});
