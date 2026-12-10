(function () {
  'use strict';

  // Mesure d'audience : rien n'est envoyé tant que Plausible n'est pas activé dans site_data.py
  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-track]');
    if (el && typeof window.plausible === 'function') {
      window.plausible(el.getAttribute('data-track'), { props: { page: document.documentElement.dataset.page || '', from: el.getAttribute('data-src') || '' } });
    }
  });

  // menu mobile
  var burger = document.querySelector('.burger'), menu = document.getElementById('menu');
  if (burger && menu) {
    var setOpen = function (open) {
      menu.classList.toggle('open', open);
      burger.setAttribute('aria-expanded', open);
      burger.textContent = open ? burger.dataset.close : burger.dataset.open;
    };
    burger.addEventListener('click', function () { setOpen(!menu.classList.contains('open')); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.classList.contains('open')) { setOpen(false); burger.focus(); }
    });
  }

  // carte Google Maps (page Venir) : l'iframe n'est créée qu'au clic, pour ne rien charger chez Google avant
  [].forEach.call(document.querySelectorAll('.gmap'), function (box) {
    var btn = box.querySelector('.gmap-load');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var f = document.createElement('iframe');
      f.src = box.dataset.src.replace(/&amp;/g, '&'); f.title = box.dataset.title;
      f.loading = 'lazy'; f.referrerPolicy = 'no-referrer-when-downgrade'; f.allowFullscreen = true;
      box.innerHTML = ''; box.appendChild(f); box.classList.add('on');
      if (typeof window.plausible === 'function') window.plausible('Carte Google', { props: { page: document.documentElement.dataset.page || '' } });
    });
  });

  // carte « Autour du gîte » : Leaflet n'est chargé que lorsque la carte approche de l'écran
  var mapEl = document.getElementById('sites-map');
  if (mapEl && 'IntersectionObserver' in window) {
    var LEAFLET = 'https://unpkg.com/leaflet@1.9.4/dist/';
    var initMap = function () {
      var d = JSON.parse(mapEl.dataset.map), L = window.L;
      var map = L.map(mapEl, { scrollWheelZoom: false, attributionControl: true });
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 17, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
      }).addTo(map);
      var pts = [[d.home.lat, d.home.lon]];
      L.marker([d.home.lat, d.home.lon], {
        icon: L.divIcon({ className: 'pin-home', html: '<span></span>', iconSize: [22, 22], iconAnchor: [11, 11] }),
        zIndexOffset: 1000, title: d.home.name, alt: d.home.name
      }).addTo(map).bindTooltip(d.home.name, { permanent: true, direction: 'right', offset: [12, 0], className: 'tip-home' });
      d.sites.forEach(function (s) {
        pts.push([s.lat, s.lon]);
        L.circleMarker([s.lat, s.lon], { radius: 7, color: '#fff', weight: 2, fillColor: '#1f2427', fillOpacity: 1 })
          .addTo(map).bindTooltip('<b>' + s.name + '</b> · ' + s.t, { direction: 'top', offset: [0, -6] })
          .bindPopup('<b>' + s.name + '</b><br>' + s.t + '<br><a href="https://www.google.com/maps/dir/?api=1&origin=' +
            d.home.lat + ',' + d.home.lon + '&destination=' + s.lat + ',' + s.lon + '" target="_blank" rel="noopener">' + d.route + '</a>');
      });
      map.fitBounds(pts, { padding: [28, 28] });
    };
    var load = function () {
      var css = document.createElement('link');
      css.rel = 'stylesheet'; css.href = LEAFLET + 'leaflet.css';
      css.integrity = 'sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY='; css.crossOrigin = '';
      document.head.appendChild(css);
      var js = document.createElement('script');
      js.src = LEAFLET + 'leaflet.js';
      js.integrity = 'sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo='; js.crossOrigin = '';
      js.onload = initMap;
      document.head.appendChild(js);
    };
    var io = new IntersectionObserver(function (entries) {
      if (entries[0].isIntersecting) { io.disconnect(); load(); }
    }, { rootMargin: '300px' });
    io.observe(mapEl);
  }

  // galerie : visionneuse plein écran
  var items = [].slice.call(document.querySelectorAll('.g-item'));
  var box = document.querySelector('.lightbox');
  if (!items.length || !box || typeof box.showModal !== 'function') return;
  var img = box.querySelector('img'), cap = box.querySelector('.lb-cap'), count = box.querySelector('.lb-count');
  var of = document.querySelector('.gallery').dataset.of, cur = 0, opener = null;

  function show(i) {
    cur = (i + items.length) % items.length;
    var it = items[cur];
    img.src = it.dataset.full;
    img.alt = it.dataset.alt;
    img.width = it.dataset.w; img.height = it.dataset.h;
    cap.textContent = it.dataset.cap;
    count.textContent = (cur + 1) + ' ' + of + ' ' + items.length;
  }
  items.forEach(function (it, i) {
    it.addEventListener('click', function () { opener = it; show(i); box.showModal(); });
  });
  box.querySelector('.lb-prev').addEventListener('click', function () { show(cur - 1); });
  box.querySelector('.lb-next').addEventListener('click', function () { show(cur + 1); });
  box.querySelector('.lb-close').addEventListener('click', function () { box.close(); });
  box.addEventListener('click', function (e) { if (e.target === box) box.close(); });
  box.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') show(cur - 1);
    if (e.key === 'ArrowRight') show(cur + 1);
  });
  box.addEventListener('close', function () { if (opener) opener.focus(); });
})();
