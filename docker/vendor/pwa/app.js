/* Red de Acopio PWA client:
 *  1. registers the service worker (offline app shell + map),
 *  2. enables "install" via the web manifest,
 *  3. queues reservations made WITHOUT connectivity and syncs them when the
 *     internet returns (reconciliation).
 */
(function () {
  // --- manifest + theme color (injected so we don't need <head> access) ---
  try {
    if (!document.querySelector('link[rel="manifest"]')) {
      var l = document.createElement('link');
      l.rel = 'manifest'; l.href = '/eden/static/vendor/pwa/manifest.json';
      document.head.appendChild(l);
    }
    if (!document.querySelector('meta[name="theme-color"]')) {
      var m = document.createElement('meta');
      m.name = 'theme-color'; m.content = '#1a7f37';
      document.head.appendChild(m);
    }
  } catch (e) {}

  // --- register the service worker ---
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/eden/acopio/sw', { scope: '/eden/' }).catch(function () {});
  }

  var QKEY = 'acopio_pending_reservations';
  function getQ() { try { return JSON.parse(localStorage.getItem(QKEY) || '[]'); } catch (e) { return []; } }
  function setQ(q) { try { localStorage.setItem(QKEY, JSON.stringify(q)); } catch (e) {} }

  function banner(msg, color, sticky) {
    var id = 'acopio-net-banner';
    var b = document.getElementById(id);
    if (!b) {
      b = document.createElement('div'); b.id = id;
      b.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99999;padding:11px 14px;font-size:14px;text-align:center;color:#fff;box-shadow:0 -2px 6px rgba(0,0,0,0.2);';
      document.body.appendChild(b);
    }
    b.style.background = color || '#0b5fa4';
    b.textContent = msg; b.style.display = 'block';
    if (!sticky) setTimeout(function () { if (b) b.style.display = 'none'; }, 4500);
  }

  function flush() {
    var q = getQ();
    if (!q.length || !navigator.onLine) return;
    var pending = q.length, done = 0, sent = 0, remaining = [];
    q.forEach(function (item) {
      var body = Object.keys(item).map(function (k) {
        return encodeURIComponent(k) + '=' + encodeURIComponent(item[k] == null ? '' : item[k]);
      }).join('&');
      fetch('/eden/acopio/reservar_api', {
        method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: body
      })
        .then(function (r) { return r.json(); })
        .then(function (res) { if (res && res.ok) sent++; else remaining.push(item); })
        .catch(function () { remaining.push(item); })
        .then(function () {
          done++;
          if (done === pending) {
            setQ(remaining);
            if (sent) banner('Se ' + (sent === 1 ? 'envió 1 reserva' : 'enviaron ' + sent + ' reservas') + ' guardada(s) sin conexión.', '#1a7f37');
            if (remaining.length) banner('Quedan ' + remaining.length + ' reserva(s) por enviar. Reintentaremos.', '#a4520b', true);
          }
        });
    });
  }

  // --- intercept the reservation form when offline ---
  var form = document.querySelector('form');
  var ta = document.querySelector('textarea[name=items_requested]');
  if (form && ta) {
    form.addEventListener('submit', function (e) {
      if (navigator.onLine) return; // online: normal POST
      e.preventDefault();
      var data = {};
      ['centro', 'full_name', 'phone', 'items_requested', 'pickup_date', 'pickup_slot'].forEach(function (n) {
        var el = form.querySelector('[name="' + n + '"]'); if (el) data[n] = el.value;
      });
      if (!data.centro || !data.full_name || !data.phone || !data.items_requested) {
        banner('Faltan datos: centro, nombre, teléfono e insumos.', '#a4520b');
        return;
      }
      var q = getQ(); q.push(data); setQ(q);
      var msg = document.createElement('div');
      msg.style.cssText = 'padding:14px;background:#fff8e1;border:1px solid #ffe082;border-radius:6px;margin:1em 0;font-size:15px;';
      msg.innerHTML = '✅ <b>Reserva guardada sin conexión.</b><br>Se enviará automáticamente cuando vuelvas a tener internet. Puedes cerrar la app.';
      form.parentNode.insertBefore(msg, form);
      form.style.display = 'none';
    });
  }

  // --- sync on load and when connection returns ---
  window.addEventListener('online', function () { banner('Conexión restablecida. Sincronizando...', '#0b5fa4'); flush(); });
  window.addEventListener('offline', function () { banner('Sin conexión. La app sigue funcionando.', '#6c757d'); });
  if (navigator.onLine) flush();
  else if (getQ().length) banner('Sin conexión. Tienes ' + getQ().length + ' reserva(s) pendiente(s) de enviar.', '#a4520b', true);
})();
