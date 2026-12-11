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

  // ================= ANIMATIONS =================
  // effet 3D lié au défilement : la grande photo du haut de page s'enfonce en perspective, le titre s'éloigne
  (function () {
    if (!document.documentElement.classList.contains('anim')) return;
    var hero = document.querySelector('.hero, .page-hero');
    if (!hero) return;
    var media = hero.querySelector('.hero-media, .page-photo'), text = hero.querySelector('.hero-in, .ph-in');
    var ticking = false;
    var draw = function () {
      ticking = false;
      var h = hero.offsetHeight || 1, p = Math.min(Math.max(window.scrollY / h, 0), 1);
      media.style.transform = 'translate3d(0,' + (p * 28).toFixed(2) + '%,0) scale(' + (1 + p * 0.16).toFixed(4) + ') rotateX(' + (p * 9).toFixed(2) + 'deg)';
      if (text) {
        text.style.transform = 'translate3d(0,' + (-p * 90).toFixed(1) + 'px,' + (-p * 160).toFixed(1) + 'px)';
        text.style.opacity = Math.max(1 - p * 1.5, 0).toFixed(3);
      }
    };
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(draw); } }, { passive: true });
    draw();
  })();

  // html.anim est posé dans <head> seulement si le visiteur n'a pas réduit les animations sur son appareil
  var root = document.documentElement, ANIM = root.classList.contains('anim'), IO = 'IntersectionObserver' in window;
  var $$ = function (sel, ctx) { return [].slice.call((ctx || document).querySelectorAll(sel)); };

  // haut de page : le titre arrive mot à mot
  var h1 = document.querySelector('.hero h1');
  if (h1) {
    if (ANIM) {
      var wi = 0, nodes = [].slice.call(h1.childNodes);
      [].slice.call(h1.querySelectorAll('em')).forEach(function (em) { nodes = nodes.concat([].slice.call(em.childNodes)); });
      nodes.forEach(function (n) {
        if (n.nodeType !== 3) return;
        var frag = document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(function (part) {
          if (!part) return;
          if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
          var w = document.createElement('span'), s = document.createElement('span');
          w.className = 'w'; s.textContent = part; s.style.setProperty('--i', wi++);
          w.appendChild(s); frag.appendChild(w);
        });
        n.parentNode.replaceChild(frag, n);
      });
    }
    h1.classList.add('words');
  }

  // apparitions au défilement : textes qui montent, photos qui se dévoilent
  var TXT = '.sec h2, .sec-head p, .lead p, .stats li, .split > div > h2, .split > div > h3, .split > div > p, .split > div > ul, .split > div > .links, ' +
            '.who > div, .info-grid > div, .checks li, .ideas li, #faq details, .book-band h2, .book-band p, .book-band .btns, .gallery li, .reviews-head, ' +
            '.prose > h2, .prose > h3, .prose > p, .prose > ul, .prose > ol, .prose > dl, .prose > table, .prose > .btns, .prose > details, ' +
            '.days > div, .end-cta, .aside .box, .platform, .addr-card, .spa-foot > *, .cols-2 > *, .trio > div';
  var IMG = '.ph:not(.hero .ph), .sites-map, .gmap';
  if (ANIM && IO) {
    var imgs = $$(IMG), seen = new Set(imgs);
    imgs.forEach(function (el) { el.classList.add('rv-img'); });
    var txts = $$(TXT).filter(function (el) { return !seen.has(el) && !el.closest('.hero, .page-head'); });
    txts.forEach(function (el) { el.classList.add('rv'); });
    var rio = new IntersectionObserver(function (entries) {
      var k = 0;
      entries.filter(function (e) { return e.isIntersecting; })
        .sort(function (a, b) { return a.target.compareDocumentPosition(b.target) & 2 ? 1 : -1; })
        .forEach(function (e) {
          e.target.style.setProperty('--d', Math.min(k++ * 0.08, 0.48) + 's');
          e.target.classList.add('in'); rio.unobserve(e.target);
        });
    }, { rootMargin: '0px 0px -8% 0px' });
    imgs.concat(txts).forEach(function (el) { rio.observe(el); });
  }

  // la ligne de trajet se dessine, les chiffres défilent
  if (IO) {
    var once = function (sel, fn, margin) {
      $$(sel).forEach(function (el) {
        var o = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { o.disconnect(); fn(el); } }, { rootMargin: margin || '0px 0px -12% 0px' });
        o.observe(el);
      });
    };
    once('.route', function (el) { el.classList.add('in'); });
    if (ANIM) once('[data-count]', function (el) {
      var end = +el.dataset.count, t0 = null, dur = 1400 + end * 6;
      var step = function (ts) {
        if (!t0) t0 = ts;
        var q = Math.min((ts - t0) / dur, 1);
        el.textContent = Math.round(end * (1 - Math.pow(1 - q, 3)));
        if (q < 1) requestAnimationFrame(step);
      };
      el.textContent = '0'; requestAnimationFrame(step);
    });
  }

  // en-tête compact, barre « Réserver » sur mobile
  var head = document.querySelector('.top'), mbook = document.querySelector('.m-book');
  var blockers = mbook ? $$('.hero, .book-band, .end-cta, .site-foot, .platforms') : [], blocked = false;
  if (mbook && IO) {
    var bio = new IntersectionObserver(function (es) {
      es.forEach(function (e) { e.target._v = e.isIntersecting; });
      blocked = blockers.some(function (b) { return b._v; });
      tick();
    });
    blockers.forEach(function (b) { bio.observe(b); });
  }
  var ticking = false;
  var tick = function () {
    var y = window.pageYOffset, vh = window.innerHeight;
    if (head) head.classList.toggle('scrolled', y > 16);
    if (mbook) mbook.classList.toggle('show', y > vh * 0.5 && !blocked);
    ticking = false;
  };
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(tick); } }, { passive: true });
  window.addEventListener('resize', tick);
  tick();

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

// ================= CALENDRIER DES DISPONIBILITÉS =================
// Les nuits réservées viennent du calendrier Gîtes de France (export iCal du propriétaire), lu par dispo.php
// sur l'hébergement IONOS. Sans données, la section reste cachée : on n'affiche jamais de disponibilités inventées. Format : { "updated": "2026-12-11T10:00:00Z", "booked": [["2027-04-10", "2027-04-12"], ...] }
// (date de départ exclue : le jour du départ d'un voyageur est libre pour une arrivée).
(function () {
  'use strict';
  var sec = document.getElementById('disponibilites');
  if (!sec || !window.fetch) return;
  var CLOSED_MONTHS = [0, 1];               // janvier, février
  var MONTHS_AHEAD = 12;

  function getJSON(url) {
    return fetch(url, { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    }).then(function (d) {
      if (!d || !Array.isArray(d.booked)) throw new Error('format');
      return d;
    });
  }
  var load = getJSON(sec.dataset.src);

  function iso(d) { return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }

  load.then(function (data) {
    var booked = {};
    data.booked.forEach(function (r) {
      var d = new Date(r[0] + 'T12:00:00'), end = new Date(r[1] + 'T12:00:00');
      for (; d < end; d.setDate(d.getDate() + 1)) booked[iso(d)] = 1;
    });
    var today = new Date(); today.setHours(12, 0, 0, 0);
    var first = new Date(today.getFullYear(), today.getMonth(), 1, 12);
    var offset = 0;
    var box = sec.querySelector('.cal-months');
    var prev = sec.querySelector('.cal-prev'), next = sec.querySelector('.cal-next');
    var fmt = new Intl.DateTimeFormat(sec.dataset.locale, { month: 'long', year: 'numeric' });
    var days = sec.dataset.days.split(' ');
    var perView = function () { return window.matchMedia('(min-width: 760px)').matches ? 2 : 1; };

    function month(m0) {
      var y = m0.getFullYear(), m = m0.getMonth();
      var html = '<div class="cal-m"><p class="cal-title">' + fmt.format(m0) + '</p><div class="cal-grid" role="grid">';
      days.forEach(function (d) { html += '<span class="cal-dow" aria-hidden="true">' + d + '</span>'; });
      var lead = (new Date(y, m, 1).getDay() + 6) % 7;
      for (var i = 0; i < lead; i++) html += '<span></span>';
      var n = new Date(y, m + 1, 0).getDate();
      for (var day = 1; day <= n; day++) {
        var d = new Date(y, m, day, 12), key = iso(d), cls = 'free';
        if (d < today) cls = 'past';
        else if (CLOSED_MONTHS.indexOf(m) > -1) cls = 'closed';
        else if (booked[key]) cls = 'booked';
        html += '<span class="cal-d ' + cls + '" role="gridcell">' + day + '</span>';
      }
      return html + '</div></div>';
    }
    function render() {
      var k = perView(), html = '';
      for (var i = 0; i < k; i++) html += month(new Date(first.getFullYear(), first.getMonth() + offset + i, 1, 12));
      box.innerHTML = html;
      prev.disabled = offset <= 0;
      next.disabled = offset + k > MONTHS_AHEAD;
    }
    prev.addEventListener('click', function () { offset = Math.max(0, offset - 1); render(); });
    next.addEventListener('click', function () { offset = Math.min(MONTHS_AHEAD, offset + 1); render(); });
    window.addEventListener('resize', render);
    render();

    var upd = sec.querySelector('.cal-upd');
    if (data.updated) {
      var t = new Date(data.updated);
      upd.textContent = sec.dataset.upd + ' : ' + t.toLocaleString(sec.dataset.locale, { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' });
    }
    sec.hidden = false;
    // le bouton de la barre sous la photo descend alors vers ce calendrier plutôt que de quitter le site
    [].forEach.call(document.querySelectorAll('.bb-cal'), function (a) { a.setAttribute('href', '#disponibilites'); a.removeAttribute('rel'); });
  }).catch(function () { /* pas encore de calendrier : la section reste cachée, le bouton mène à Gîtes de France */ });
})();
