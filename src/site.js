(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Dialogs that also work on older phones without <dialog> ---------- */
  var shade = null;
  function openDialog(d) {
    if (typeof d.showModal === 'function') { d.showModal(); return; }
    d.setAttribute('open', '');
    d.classList.add('fallback-open');
    shade = shade || document.createElement('div');
    shade.className = 'dialog-shade';
    shade.onclick = function () { closeDialog(d); };
    document.body.appendChild(shade);
  }
  function closeDialog(d) {
    if (typeof d.close === 'function' && d.open) { d.close(); return; }
    d.removeAttribute('open');
    d.classList.remove('fallback-open');
    if (shade && shade.parentNode) shade.parentNode.removeChild(shade);
    d.dispatchEvent(new Event('close'));
  }
  function isOpen(d) { return d.open || d.hasAttribute('open'); }

  /* ---------- Images: if one fails, hide the broken-image icon and show the dark panel ---------- */
  document.addEventListener('error', function (e) {
    var t = e.target;
    if (t && t.tagName === 'IMG') {
      if (t.srcset && !t.getAttribute('data-retry')) {
        // retry once with the plain medium-size file
        t.setAttribute('data-retry', '1');
        t.removeAttribute('srcset');
        t.src = t.src.split('?')[0] + '?format=750w';
      } else {
        t.classList.add('img-failed');
        if (t.classList.contains('logo')) {
          t.hidden = true;
          var lt = t.parentNode.querySelector('.logo-text');
          if (lt) lt.hidden = false;
        }
      }
    }
  }, true);
  var root = document.documentElement;
  if (!reduce) root.classList.add('motion');

  /* ---------- Cookie consent ----------
     One strictly necessary item ("egg-consent" in local storage) remembers the choice.
     Embedded media (YouTube, EGG Stream, Google Maps) is blocked until the visitor agrees.
     Consent expires after data-consent-days (default 182, about six months, per DPC guidance). */
  var CKEY = 'egg-consent';
  var MAXAGE = (+root.getAttribute('data-consent-days') || 182) * 864e5;
  var memConsent = null;
  function readConsent() {
    var c = memConsent;
    try { c = JSON.parse(localStorage.getItem(CKEY)) || memConsent; } catch (e) {}
    if (!c || !c.ts || Date.now() - c.ts > MAXAGE) return null;
    return c;
  }
  function writeConsent(media) {
    var c = { v: 1, media: !!media, ts: Date.now() };
    memConsent = c;
    try { localStorage.setItem(CKEY, JSON.stringify(c)); } catch (e) {}
    banner && (banner.hidden = true);
    applyConsent();
    document.dispatchEvent(new CustomEvent('egg:consent', { detail: c }));
  }
  function mediaAllowed() { var c = readConsent(); return !!(c && c.media); }
  var banner = document.getElementById('cookie-banner');
  var cdlg = document.getElementById('cookie-dialog');
  if (banner && !readConsent()) banner.hidden = false;

  function loadMap(wrap) {
    if (wrap.querySelector('iframe')) return;
    var f = document.createElement('iframe');
    f.className = 'map';
    f.title = wrap.getAttribute('data-map-title') || 'Map';
    f.loading = 'lazy';
    f.referrerPolicy = 'no-referrer-when-downgrade';
    f.src = wrap.getAttribute('data-map-src');
    wrap.innerHTML = '';
    wrap.appendChild(f);
  }
  function applyConsent() {
    if (mediaAllowed()) document.querySelectorAll('.map-wrap').forEach(loadMap);
  }
  applyConsent();

  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-consent],[data-cookie-settings],[data-load-map]');
    if (!t) return;
    if (t.hasAttribute('data-load-map')) { loadMap(t.closest('.map-wrap')); return; }
    if (t.hasAttribute('data-cookie-settings')) {
      e.preventDefault();
      if (!cdlg) return;
      cdlg.querySelector('#cd-media').checked = mediaAllowed();
      openDialog(cdlg);
      return;
    }
    var v = t.getAttribute('data-consent');
    if (v === 'all') writeConsent(true);
    else if (v === 'none') writeConsent(false);
    else if (v === 'save') writeConsent(cdlg.querySelector('#cd-media').checked);
    if (cdlg && isOpen(cdlg)) closeDialog(cdlg);
    // consent withdrawn while a map is showing: reload so the third-party frame is removed
    if (!mediaAllowed() && document.querySelector('.map-wrap iframe')) location.reload();
  });

  /* ---------- Menu: mobile toggle ---------- */
  var menuBtn = document.querySelector('.menu-btn');
  var nav = document.getElementById('nav');
  function setMenu(open) {
    nav.classList.toggle('open', open);
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    menuBtn.textContent = open ? 'Close' : 'Menu';
    document.body.classList.toggle('menu-open', open);
  }
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () { setMenu(!nav.classList.contains('open')); });
  }

  /* ---------- Menu: dropdowns (hover on desktop, click and keyboard everywhere) ---------- */
  var dds = Array.prototype.slice.call(document.querySelectorAll('.dd'));
  function closeAll(except) {
    dds.forEach(function (d) {
      if (d === except) return;
      d.classList.remove('open');
      d.querySelector('.dd-btn').setAttribute('aria-expanded', 'false');
    });
  }
  dds.forEach(function (dd) {
    var b = dd.querySelector('.dd-btn');
    var links = dd.querySelectorAll('.dd-panel a');
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = !dd.classList.contains('open');
      closeAll(dd);
      dd.classList.toggle('open', open);
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    b.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        e.stopPropagation();
        closeAll(dd);
        dd.classList.add('open');
        b.setAttribute('aria-expanded', 'true');
        if (links[0]) links[0].focus();
      }
    });
    dd.addEventListener('keydown', function (e) {
      var i = Array.prototype.indexOf.call(links, document.activeElement);
      if (e.key === 'Escape') { closeAll(); b.focus(); }
      else if (e.key === 'ArrowDown' && i > -1) { e.preventDefault(); links[Math.min(i + 1, links.length - 1)].focus(); }
      else if (e.key === 'ArrowUp' && i > -1) { e.preventDefault(); if (i === 0) b.focus(); else links[i - 1].focus(); }
    });
    dd.addEventListener('focusout', function (e) {
      if (!dd.contains(e.relatedTarget)) { dd.classList.remove('open'); b.setAttribute('aria-expanded', 'false'); }
    });
    dd.addEventListener('mouseenter', function () { if (window.matchMedia('(hover: hover)').matches) b.setAttribute('aria-expanded', 'true'); });
    dd.addEventListener('mouseleave', function () { if (!dd.classList.contains('open')) b.setAttribute('aria-expanded', 'false'); });
  });
  document.addEventListener('click', function () { closeAll(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && nav && nav.classList.contains('open')) { setMenu(false); menuBtn.focus(); }
    if (e.key === 'Escape') document.querySelectorAll('dialog.fallback-open').forEach(closeDialog);
  });
  // close the full-screen phone menu when a link in it is tapped
  if (nav) nav.addEventListener('click', function (e) { if (e.target.closest('a') && nav.classList.contains('open')) setMenu(false); });

  /* ---------- Header: shrink, hide on scroll down, progress line ---------- */
  var header = document.querySelector('.site-header');
  var bar = document.querySelector('.progress');
  var hero = document.querySelector('.parallax');
  var lastY = window.scrollY, ticking = false;
  function onScroll() {
    var y = window.scrollY;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (bar) bar.style.transform = 'scaleX(' + (max > 0 ? y / max : 0) + ')';
    header.classList.toggle('scrolled', y > 40);
    var anyOpen = dds.some(function (d) { return d.classList.contains('open'); }) || (nav && nav.classList.contains('open'));
    if (!reduce && !anyOpen) header.classList.toggle('tuck', y > lastY && y > 300);
    if (y < lastY) header.classList.remove('tuck');
    if (hero && !reduce && y < window.innerHeight * 1.2) hero.style.translate = '0 ' + (y * 0.3).toFixed(1) + 'px';
    lastY = y;
    ticking = false;
  }
  window.addEventListener('scroll', function () {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  onScroll();

  /* ---------- Pause buttons for the moving strips ---------- */
  document.querySelectorAll('.marquee-toggle').forEach(function (b) {
    b.addEventListener('click', function () {
      var on = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.setAttribute('aria-label', (on ? 'Play ' : 'Pause ') + b.getAttribute('aria-label').replace(/^(Play|Pause) /, ''));
      var host = b.closest('.marquee, .testimonials');
      if (host) host.classList.toggle('paused', on);
    });
  });

  /* ---------- Headings rise in word by word ---------- */
  if (!reduce) {
    document.querySelectorAll('.section-head h2, .story h2, .page-hero h1, .foot-cta, .tax-band h2, .dept h2').forEach(function (h) {
      if (h.children.length) return;
      var words = h.textContent.trim().split(/\s+/);
      h.textContent = '';
      words.forEach(function (w, i) {
        var outer = document.createElement('span'); outer.className = 'w';
        var inner = document.createElement('span'); inner.textContent = w;
        outer.style.setProperty('--wi', i);
        outer.appendChild(inner); h.appendChild(outer);
        if (i < words.length - 1) h.appendChild(document.createTextNode(' '));
      });
      h.classList.add('split');
    });
  }

  /* ---------- Mouse-only effects: tilt, play cursor, magnetic buttons ---------- */
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (finePointer && !reduce) {
    // tilt + sheen on video thumbnails
    document.querySelectorAll('.card .thumb, .reel').forEach(function (el) {
      el.addEventListener('pointermove', function (e) {
        var r = el.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        el.style.setProperty('--ry', ((px - 0.5) * 8).toFixed(2) + 'deg');
        el.style.setProperty('--rx', ((0.5 - py) * 8).toFixed(2) + 'deg');
        el.style.setProperty('--gx', (px * 100).toFixed(1) + '%');
        el.style.setProperty('--gy', (py * 100).toFixed(1) + '%');
      });
      el.addEventListener('pointerleave', function () {
        el.style.setProperty('--rx', '0deg'); el.style.setProperty('--ry', '0deg');
      });
    });

    // floating "Play" bubble that follows the mouse over anything that plays a video
    var pc = document.createElement('div');
    pc.className = 'play-cursor'; pc.setAttribute('aria-hidden', 'true'); pc.textContent = 'Play';
    document.body.appendChild(pc);
    root.classList.add('has-cursor');
    var tx = -200, ty = -200, cx = -200, cy = -200, raf = null;
    function follow() {
      cx += (tx - cx) * 0.22; cy += (ty - cy) * 0.22;
      pc.style.setProperty('--x', cx.toFixed(1) + 'px'); pc.style.setProperty('--y', cy.toFixed(1) + 'px');
      raf = (Math.abs(tx - cx) > 0.3 || Math.abs(ty - cy) > 0.3) ? requestAnimationFrame(follow) : null;
    }
    document.addEventListener('pointermove', function (e) {
      tx = e.clientX; ty = e.clientY;
      var over = e.target.closest && e.target.closest('[data-video]') && !document.querySelector('dialog[open]');
      if (over && !pc.classList.contains('on')) { cx = tx; cy = ty; }
      pc.classList.toggle('on', !!over);
      if (!raf) raf = requestAnimationFrame(follow);
    }, { passive: true });
    document.addEventListener('pointerdown', function () { pc.classList.remove('on'); });

    // buttons lean towards the mouse
    document.querySelectorAll('.btn').forEach(function (b) {
      b.addEventListener('pointermove', function (e) {
        var r = b.getBoundingClientRect();
        b.style.setProperty('--mx', ((e.clientX - r.left - r.width / 2) * 0.18).toFixed(1) + 'px');
        b.style.setProperty('--my', ((e.clientY - r.top - r.height / 2) * 0.3).toFixed(1) + 'px');
        b.classList.add('mag');
      });
      b.addEventListener('pointerleave', function () { b.style.setProperty('--mx', '0px'); b.style.setProperty('--my', '0px'); });
    });
  }

  /* ---------- Scroll reveals with a gentle stagger ---------- */
  if (!reduce && 'IntersectionObserver' in window) {
    var sel = ['.story > *', '.facts > div', '.section-head', '.trio > div', '.card', '.reel', '.founder',
      '.post', '.person', '.why > div', '.routes tbody tr', '.svc > *', '.loc', 'form.enquiry',
      '.contacts > *', '.dept h2', '.foot-cta', '.testimonials .qrows', '.page-hero .wrap > *', '.tax-band .wrap > *', '.stills img', '.article > *'];
    var els = document.querySelectorAll(sel.join(','));
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    els.forEach(function (el) {
      if (el.closest('.hero')) return;
      var sibs = Array.prototype.filter.call(el.parentNode.children, function (c) { return c.matches(sel.join(',')); });
      var i = sibs.indexOf(el);
      el.style.setProperty('--d', Math.min(i % 4, 4) * 0.09 + 's');
      el.classList.add('reveal');
      if (el.matches('.card, .founder, .person')) el.classList.add('reveal-img');
      io.observe(el);
    });

    /* Count-up numbers */
    var counters = document.querySelectorAll('[data-count]');
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        cio.unobserve(en.target);
        var el = en.target, end = +el.getAttribute('data-count'), t0 = null;
        function step(t) {
          if (!t0) t0 = t;
          var p = Math.min((t - t0) / 1400, 1);
          el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3)));
          if (p < 1) requestAnimationFrame(step);
        }
        el.textContent = '0';
        requestAnimationFrame(step);
      });
    }, { threshold: 0.6 });
    counters.forEach(function (c) { cio.observe(c); });
  }

  /* ---------- Page transitions between internal pages ---------- */
  if (!reduce) {
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[href]');
      if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target === '_blank') return;
      var href = a.getAttribute('href');
      if (!href || href.charAt(0) === '#' || /^(mailto|tel|https?):/i.test(href)) return;
      var url = new URL(a.href, location.href);
      if (url.origin !== location.origin || (url.pathname === location.pathname && url.hash)) return;
      e.preventDefault();
      document.body.classList.add('leaving');
      setTimeout(function () { location.href = a.href; }, 220);
    });
    window.addEventListener('pageshow', function (e) { if (e.persisted) document.body.classList.remove('leaving'); });
  }

  /* ---------- Video player dialog ----------
     data-video="yt:ID"  -> YouTube (privacy-enhanced)
     data-video="egg:ID" -> eggstream.tv player */
  var dlg = document.getElementById('player');
  if (dlg) {
    var frame = dlg.querySelector('.frame');
    var title = dlg.querySelector('.bar strong');
    var out = dlg.querySelector('.bar a');
    var lastBtn = null;

    function urls(spec) {
      var p = spec.split(':'), host = p[0], id = p.slice(1).join(':');
      if (host === 'yt') return {
        embed: 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0&playsinline=1',
        open: 'https://www.youtube.com/watch?v=' + id, label: 'Open on YouTube'
      };
      return {
        embed: 'https://eggstream.tv/player?link=' + id,
        open: 'https://eggstream.tv/player?link=' + id, label: 'Open on EGG Stream'
      };
    }
    function hostName(spec) { return spec.indexOf('yt:') === 0 ? 'YouTube (Google)' : 'EGG Stream (Kollaborate)'; }
    function showGate(spec, name) {
      var u = urls(spec);
      frame.classList.add('gated');
      frame.innerHTML = '<div class="gate"><h3></h3><p></p><div class="row">' +
        '<button class="btn btn-sm btn-solid" type="button" data-once>Play this video</button>' +
        '<button class="btn btn-sm" type="button" data-always>Always allow embedded media</button></div>' +
        '<p class="small"><a target="_blank" rel="noopener"></a></p></div>';
      frame.querySelector('h3').textContent = name || 'Video';
      frame.querySelector('p').textContent = 'This video is hosted by ' + hostName(spec) + '. Playing it here lets them set cookies and receive your IP address.';
      var a = frame.querySelector('a'); a.href = u.open; a.textContent = u.label + ' instead';
      frame.querySelector('[data-once]').addEventListener('click', function () { openVideo(spec, name, true); });
      frame.querySelector('[data-always]').addEventListener('click', function () { writeConsent(true); openVideo(spec, name, true); });
      title.textContent = name || '';
      out.href = u.open; out.textContent = u.label;
      if (!isOpen(dlg)) openDialog(dlg);
      var first = frame.querySelector('[data-once]'); if (first) first.focus();
    }
    function openVideo(spec, name, ok) {
      if (!ok && !mediaAllowed()) { showGate(spec, name); return; }
      var u = urls(spec);
      frame.innerHTML = '';
      frame.classList.remove('gated');
      var f = document.createElement('iframe');
      f.src = u.embed;
      f.title = name || 'Video';
      f.allow = 'autoplay; fullscreen; picture-in-picture; encrypted-media';
      f.allowFullscreen = true;
      f.setAttribute('allowfullscreen', '');
      f.setAttribute('playsinline', '');
      frame.appendChild(f);
      title.textContent = name || '';
      out.href = u.open;
      out.textContent = u.label;
      if (!isOpen(dlg)) openDialog(dlg);
    }
    function closeVideo() { frame.innerHTML = ''; if (isOpen(dlg)) closeDialog(dlg); }

    document.addEventListener('click', function (e) {
      var t = e.target.closest('[data-video]');
      if (!t) return;
      e.preventDefault();
      lastBtn = t;
      openVideo(t.getAttribute('data-video'), t.getAttribute('data-title'));
    });
    dlg.querySelector('.close').addEventListener('click', closeVideo);
    dlg.addEventListener('click', function (e) { if (e.target === dlg) closeVideo(); });
    dlg.addEventListener('close', function () { frame.innerHTML = ''; if (lastBtn) lastBtn.focus(); });
  }

  /* ---------- Stream filters ---------- */
  var chips = document.querySelectorAll('.chip[data-filter]');
  if (chips.length) {
    var items = document.querySelectorAll('.card[data-kind]');
    var count = document.querySelector('.count');
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        var f = c.getAttribute('data-filter');
        chips.forEach(function (o) { o.setAttribute('aria-pressed', o === c ? 'true' : 'false'); });
        var n = 0;
        items.forEach(function (it) {
          var show = f === 'all' || it.getAttribute('data-kind').split(' ').indexOf(f) > -1;
          it.hidden = !show;
          it.classList.remove('pop');
          if (show) {
            it.classList.add('in');
            if (!reduce) { it.style.setProperty('--d', Math.min(n, 8) * 0.04 + 's'); void it.offsetWidth; it.classList.add('pop'); }
            n++;
          }
        });
        if (count) count.textContent = n + (n === 1 ? ' title' : ' titles');
      });
    });
  }

  /* ---------- Contact form: opens the visitor's email app ----------
     Swap for a form service (Netlify Forms, Formspree) when the site goes live. */
  var form = document.querySelector('form.enquiry:not(.test-form)');
  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = new FormData(form);
      var subject = (d.get('service') || 'Enquiry') + ' enquiry from ' + (d.get('name') || '');
      var body = 'Name: ' + d.get('name') + '\nCompany: ' + (d.get('company') || '') +
        '\nEmail: ' + d.get('email') + '\nService: ' + d.get('service') + '\n\n' + d.get('message');
      window.location.href = 'mailto:' + form.getAttribute('data-to') +
        '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
    });
  }

  /* ---------- Contact form test page: sends to the test inbox through FormSubmit ---------- */
  var tf = document.querySelector('form.test-form');
  if (tf) {
    var to = tf.getAttribute('data-to');
    var endpoint = tf.getAttribute('data-endpoint');
    var statusEl = tf.querySelector('.form-status');
    var errEl = tf.querySelector('.form-error');
    var sendBtn = tf.querySelector('button[type="submit"]');
    function val(n) { var el = tf.elements[n]; return el ? el.value.trim() : ''; }
    function compose() {
      var subject = (val('service') || 'Enquiry') + ' enquiry from ' + (val('name') || '(no name)') + ' [TEST]';
      var body = 'Name: ' + val('name') + '\nCompany: ' + val('company') + '\nEmail: ' + val('email') +
        '\nService: ' + val('service') + '\n\n' + val('message') + '\n\n(Sent from the EGG website contact form test page)';
      return { subject: subject, body: body };
    }
    function mailto() {
      var m = compose();
      return 'mailto:' + to + '?subject=' + encodeURIComponent(m.subject) + '&body=' + encodeURIComponent(m.body);
    }
    function preview() {
      var m = compose();
      tf.parentNode.parentNode.querySelector('[data-pv="subject"]').textContent = m.subject;
      tf.parentNode.parentNode.querySelector('[data-pv="body"]').textContent = m.body;
      tf.parentNode.parentNode.querySelector('[data-pv="email"]').textContent = val('email') || '(your email)';
    }
    function show(kind, html) {
      statusEl.hidden = false;
      statusEl.className = 'form-status ' + kind;
      statusEl.innerHTML = html;
    }
    tf.addEventListener('input', preview);
    tf.addEventListener('change', preview);
    preview();

    tf.addEventListener('submit', function (e) {
      e.preventDefault();
      // simple checks with clear messages
      var missing = [];
      ['name', 'email'].forEach(function (n) {
        var f = tf.elements[n].closest('.field');
        var bad = !val(n) || (n === 'email' && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(val(n)));
        f.classList.toggle('invalid', bad);
        if (bad) missing.push(n === 'email' ? 'a valid email address' : 'your name');
      });
      if (missing.length) {
        errEl.hidden = false;
        errEl.textContent = 'Add ' + missing.join(' and ') + ' to send the test.';
        tf.querySelector('.invalid input').focus();
        return;
      }
      errEl.hidden = true;
      if (val('_honey')) return; // a bot filled the hidden field

      // Opened straight from disk: FormSubmit can't accept it, so use the email app
      if (!/^https?:$/.test(location.protocol)) {
        window.location.href = mailto();
        show('', '<p>This page is open from your computer, so your email app has opened with the test enquiry addressed to ' + to + '. Press send there.</p>');
        return;
      }

      var m = compose();
      sendBtn.disabled = true;
      sendBtn.textContent = 'Sending…';
      show('', '<p>Sending to ' + to + '…</p>');
      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({
          name: val('name'), company: val('company'), email: val('email'), service: val('service'),
          message: val('message'), _subject: m.subject, _replyto: val('email'),
          _template: 'table', _captcha: 'false'
        })
      }).then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          var success = res.ok && (res.j.success === true || res.j.success === 'true');
          if (success) {
            show('ok', '<p><strong>Sent.</strong> The test enquiry is on its way to ' + to + '.</p>' +
              '<p>If this is the first test, ' + to + ' will get an email from FormSubmit asking to activate the form. Click Activate Form, then send one more test.</p>');
          } else {
            var msg = (res.j && res.j.message) ? String(res.j.message) : 'The form service didn\'t accept the message.';
            show('err', '<p><strong>Not sent.</strong> ' + msg.replace(/</g, '&lt;') + '</p><p><a href="' + mailto() + '">Send it with your email app instead</a></p>');
          }
        })
        .catch(function () {
          show('err', '<p><strong>Not sent.</strong> The form service couldn\'t be reached. Check your internet connection, or <a href="' + mailto() + '">send it with your email app instead</a>.</p>');
        })
        .then(function () { sendBtn.disabled = false; sendBtn.textContent = 'Send test enquiry'; });
    });
  }
})();
