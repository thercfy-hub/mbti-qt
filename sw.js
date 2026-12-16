/* 청매묵상 서비스워커 — 오프라인에서도 앱이 열리게 캐시해요. */
var CACHE = 'cheongmae-v32';
var CORE = ['index.html', 'manifest.json', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) { return c.addAll(CORE); }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  if (e.request.method !== 'GET') return;
  var url = new URL(e.request.url);
  if (url.origin !== self.location.origin) return;
  var isNav = e.request.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html');
  if (isNav) {
    // 내비게이션: 네트워크 우선, 실패하면 캐시
    e.respondWith(
      fetch(e.request, { cache: 'no-cache' }).then(function (res) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
        return res;
      }).catch(function () { return caches.match('index.html'); })
    );
  } else {
    // 그 외 같은 출처 파일: 캐시 우선, 없으면 네트워크
    e.respondWith(
      caches.match(e.request).then(function (hit) {
        return hit || fetch(e.request);
      })
    );
  }
});
