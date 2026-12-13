// SEC Calculaties – kleine, afhankelijkheidsvrije scripts.
(function () {
  var toggle = document.querySelector('.menu-toggle');
  var nav = document.getElementById('site-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('is-open')) {
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
      }
    });
  }
  var y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();

  // Cookiemelding: Google Analytics meet pas na 'Accepteren' (Consent Mode, basis).
  var banner = document.getElementById('cookie');
  var KEY = 'sec-cookie-keuze';
  function choice() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function save(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  if (banner) {
    if (!choice()) banner.hidden = false;
    banner.addEventListener('click', function (e) {
      var b = e.target.closest('[data-cookie]');
      if (!b) return;
      var yes = b.getAttribute('data-cookie') === 'ja';
      save(yes ? 'ja' : 'nee');
      if (yes && window.gtag) {
        window.gtag('consent', 'update', { analytics_storage: 'granted' });
        window.dataLayer.push({ event: 'cookie_toestemming' });
      } else if (!yes && window.gtag) {
        window.gtag('consent', 'update', { analytics_storage: 'denied' });
      }
      banner.hidden = true;
    });
    document.querySelectorAll('[data-cookie-open]').forEach(function (el) {
      el.addEventListener('click', function () { banner.hidden = false; banner.querySelector('button').focus(); });
    });
  }
})();
