(function () {
  'use strict';
  // Formulaires simples du site : demande de partenariat (/offres-partenaires) et avis (/avis).
  var form = document.querySelector('form.partner-form');
  if (!form) return;
  var endpoint = form.getAttribute('data-endpoint') || '/api/partner-request';
  var success = form.getAttribute('data-success') || 'Merci ! Votre demande est bien reçue, nous vous recontactons rapidement.';
  var status = form.querySelector('[role=status]');
  function cookie(name) {
    var m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : '';
  }
  // Délai maximum : sur un réseau qui traîne, le bouton ne reste pas bloqué sur « Envoi… » (29/11/2026).
  function delai(ms) {
    try { if (window.AbortSignal && AbortSignal.timeout) return AbortSignal.timeout(ms); } catch (e) { /* ancien navigateur */ }
    var c = new AbortController(); setTimeout(function () { c.abort(); }, ms); return c.signal;
  }
  function inApp() {
    // Appli Android (TWA) ou appli installée : affichage sans barre du navigateur.
    try { return matchMedia('(display-mode: standalone)').matches || document.referrer.indexOf('android-app://') === 0; }
    catch (e) { return false; }
  }
  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    var button = form.querySelector('button[type=submit]');
    var data = {};
    new FormData(form).forEach(function (value, key) { data[key] = String(value).trim(); });
    data.appli = inApp() ? '1' : '0';
    button.disabled = true;
    status.textContent = 'Envoi…';
    try {
      var token = cookie('teranga_csrf');
      if (!token) {
        var r = await fetch('/csrf', { credentials: 'same-origin', cache: 'no-store', signal: delai(10000) });
        token = ((await r.json()) || {}).token || cookie('teranga_csrf');
      }
      var res = await fetch(endpoint, {
        method: 'POST', credentials: 'same-origin', signal: delai(30000),
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token },
        body: JSON.stringify(data)
      });
      var body = await res.json().catch(function () { return {}; });
      if (!res.ok) throw new Error(body.error || 'Erreur');
      form.reset();
      status.textContent = success;
    } catch (e) {
      var delaiDepasse = e && (e.name === 'TimeoutError' || e.name === 'AbortError');
      status.textContent = (!delaiDepasse && e && e.message && e.message !== 'csrf') ? e.message : "L'envoi n'a pas fonctionné. Réessayez dans un instant.";
      button.disabled = false;
    }
  });
})();
