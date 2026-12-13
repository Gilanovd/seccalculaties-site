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

  // Cookiemelding met Consent Mode: niets meten tot de bezoeker toestemming geeft.
  var banner = document.getElementById('cookie');
  var KEY = 'sec-cookies';
  function getChoice() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function apply(cats) {
    try { localStorage.setItem(KEY, cats.join(',')); } catch (e) {}
    if (!window.gtag) return;
    var stat = cats.indexOf('stat') > -1, mkt = cats.indexOf('mkt') > -1;
    var m = mkt ? 'granted' : 'denied';
    window.gtag('consent', 'update', { analytics_storage: stat ? 'granted' : 'denied', ad_storage: m, ad_user_data: m, ad_personalization: m });
    if (stat) window.dataLayer.push({ event: 'cookie_toestemming' });
  }
  if (banner) {
    var prefs = banner.querySelector('.cookie-prefs');
    var boxes = banner.querySelectorAll('[data-cookie-cat]');
    var btnAdjust = banner.querySelector('[data-cookie="aanpassen"]');
    var btnSave = banner.querySelector('[data-cookie="opslaan"]');
    function open(showPrefs) {
      var c = getChoice() || '';
      boxes.forEach(function (b) { b.checked = c.indexOf(b.getAttribute('data-cookie-cat')) > -1; });
      prefs.hidden = !showPrefs; btnSave.hidden = !showPrefs; btnAdjust.hidden = !!showPrefs;
      banner.hidden = false;
    }
    if (getChoice() === null) open(false);
    banner.addEventListener('click', function (e) {
      var b = e.target.closest('[data-cookie]');
      if (!b) return;
      var what = b.getAttribute('data-cookie');
      if (what === 'aanpassen') { open(true); return; }
      var cats = [];
      if (what === 'alles') cats = ['stat', 'mkt'];
      else boxes.forEach(function (x) { if (x.checked) cats.push(x.getAttribute('data-cookie-cat')); });
      apply(cats);
      banner.hidden = true;
    });
    document.querySelectorAll('[data-cookie-open]').forEach(function (el) {
      el.addEventListener('click', function () { open(true); banner.querySelector('[data-cookie]').focus(); });
    });
  }

  // Klikken op bellen, mailen en 'plattegronden sturen' doorgeven aan Tag Manager (voor conversies in GA4).
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href^="tel:"], a[href^="mailto:"]');
    if (!a) return;
    var href = a.getAttribute('href');
    var type = a.getAttribute('data-conversie') || (href.indexOf('tel:') === 0 ? 'bellen'
      : (href.indexOf('subject=') > -1 ? 'plattegronden_sturen' : 'mailen'));
    var plek = a.closest('.actionbar') ? 'mobiele balk' : a.closest('.topbar') ? 'bovenbalk'
      : a.closest('.header') ? 'menu' : a.closest('.footer') ? 'voettekst' : 'pagina';
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: 'contact_klik', contact_type: type, contact_plek: plek });
  });
})();
