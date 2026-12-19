/* LabLink Voice WordPress widget. No external assets. Talks only to the
   WordPress REST proxy (nonce); the proxy forwards to the LabLink backend. */
(function () {
  'use strict';
  var cfg = window.LabLinkWP || {};

  function api(path, opts) {
    opts = opts || {};
    opts.headers = Object.assign({ 'Content-Type': 'application/json', 'X-WP-Nonce': cfg.nonce || '' }, opts.headers || {});
    return fetch(cfg.rest + path, opts).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) {
        if (!r.ok) throw new Error(d.error || d.message || ('HTTP ' + r.status));
        return d;
      });
    });
  }
  function el(root, sel) { return root.querySelector(sel); }
  function els(root, sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }

  function init(root) {
    var mode = root.getAttribute('data-mode') || 'full';
    var countrySel = el(root, '.ll-country'), langSel = el(root, '.ll-language');
    var locales = {}, dial = {}, started = false;
    var sessionId = 'wp-' + Math.random().toString(36).slice(2, 10);

    /* tabs */
    els(root, '.ll-tab').forEach(function (tab) {
      tab.addEventListener('click', function () {
        els(root, '.ll-tab').forEach(function (t) { t.classList.toggle('is-active', t === tab); });
        els(root, '.ll-panel').forEach(function (p) { p.hidden = p.getAttribute('data-panel') !== tab.getAttribute('data-tab'); });
      });
    });

    /* pickers */
    api('/worldwide').then(function (d) {
      (d.countries || []).forEach(function (c) {
        dial[c.iso2] = c.dial_code;
        var o = document.createElement('option');
        o.value = c.iso2; o.textContent = c.name + ' (' + c.dial_code + ')';
        countrySel.appendChild(o);
      });
      countrySel.value = 'CM';
      (d.languages || []).forEach(function (l) {
        locales[l.code] = l.locale;
        var o = document.createElement('option');
        o.value = l.code;
        o.textContent = l.name + (l.full_agent ? '' : ' (greeting + English)');
        langSel.appendChild(o);
      });
      langSel.value = 'en';
      syncPhone();
    }).catch(function () { /* pickers stay empty; chat still works in English */ });

    /* catalog + booking test select */
    var catalogBox = el(root, '.ll-catalog'), testSel = el(root, '.ll-test-select'), tests = [];
    function renderCatalog(q) {
      if (!catalogBox) return;
      q = (q || '').toLowerCase();
      catalogBox.innerHTML = '';
      var shown = 0;
      tests.forEach(function (t) {
        var hay = (t.name_en + ' ' + t.name_fr + ' ' + (t.aliases || []).join(' ') + ' ' + t.category).toLowerCase();
        if (q && hay.indexOf(q) === -1) return;
        if (++shown > 60) return;
        var d = document.createElement('div'); d.className = 'll-test';
        var b = document.createElement('strong'); b.textContent = t.name_en;
        var s = document.createElement('span');
        s.textContent = ' · ' + t.name_fr + ' · ' + t.sample + ' · ' + t.turnaround + ' (varies by laboratory)';
        d.appendChild(b); d.appendChild(s); catalogBox.appendChild(d);
      });
      if (!shown) catalogBox.textContent = 'No test matches. / Aucun examen trouvé.';
    }
    if (catalogBox || testSel) {
      api('/catalog').then(function (d) {
        tests = d.tests || [];
        if (testSel) tests.forEach(function (t) {
          var o = document.createElement('option');
          o.value = t.id; o.textContent = t.name_en + ' / ' + t.name_fr;
          testSel.appendChild(o);
        });
        renderCatalog('');
      }).catch(function () { if (catalogBox) catalogBox.textContent = 'Catalog loading failed — retry shortly.'; });
    }
    var search = el(root, '.ll-cat-search');
    if (search) search.addEventListener('input', function () { renderCatalog(search.value); });

    /* chat */
    var transcript = el(root, '.ll-transcript'), status = el(root, '.ll-status');
    function bubble(text, cls) {
      if (!transcript) return;
      var d = document.createElement('div'); d.className = 'll-msg ' + cls; d.textContent = text;
      transcript.appendChild(d); transcript.scrollTop = transcript.scrollHeight;
    }
    function speak(text, locale) {
      if (!('speechSynthesis' in window)) return;
      speechSynthesis.cancel();
      var u = new SpeechSynthesisUtterance(text);
      u.lang = locale || locales[langSel.value] || 'en-US';
      var v = speechSynthesis.getVoices().filter(function (x) {
        return x.lang && x.lang.toLowerCase().indexOf(u.lang.slice(0, 2).toLowerCase()) === 0;
      })[0];
      if (v) u.voice = v;
      speechSynthesis.speak(u);
    }
    function send(text) {
      bubble(text, 'user');
      if (status) status.textContent = 'LabLink is replying… (first reply may take up to a minute)';
      return api('/simulate', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId, text: text, country: countrySel.value, lang: langSel.value })
      }).then(function (d) {
        bubble(d.reply, 'agent'); speak(d.reply, d.locale);
        if (status) status.textContent = d.action === 'handoff'
          ? 'Safety handoff — on a phone call this connects you to a human.'
          : 'Your turn — talk, tap a chip, or type.';
      }).catch(function (e) {
        bubble('Connection problem: ' + e.message, 'sys');
        if (status) status.textContent = 'Not connected — please retry.';
      });
    }
    function sendSeq(seq) {
      return seq.split('|').reduce(function (p, t) { return p.then(function () { return send(t); }); }, Promise.resolve());
    }
    var startBtn = el(root, '.ll-start');
    if (startBtn) startBtn.addEventListener('click', function () {
      if (started) { bubble('Call already started — talk or type.', 'sys'); return; }
      started = true; send('hello');
    });
    els(root, '.ll-chips button').forEach(function (b) {
      b.addEventListener('click', function () {
        if (!started) { started = true; send('hello').then(function () { sendSeq(b.getAttribute('data-send')); }); }
        else sendSeq(b.getAttribute('data-send'));
      });
    });
    var textInput = el(root, '.ll-text');
    function sendTyped() {
      var t = textInput.value.trim(); if (!t) return;
      textInput.value = ''; started = true; send(t);
    }
    var sendBtn = el(root, '.ll-send');
    if (sendBtn) sendBtn.addEventListener('click', sendTyped);
    if (textInput) textInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') sendTyped(); });

    var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    var mic = el(root, '.ll-mic');
    if (mic) {
      if (!SR) {
        mic.disabled = true; mic.textContent = '⌨️';
        mic.title = 'Voice input not supported in this browser — type, or use Chrome on Android.';
      } else {
        var rec = new SR(); rec.interimResults = false; rec.maxAlternatives = 1;
        rec.onresult = function (e) { started = true; send(e.results[0][0].transcript); };
        rec.onend = function () { mic.classList.remove('listening'); };
        rec.onerror = function (e) {
          mic.classList.remove('listening');
          if (status) status.textContent = 'Mic error (' + e.error + '). Allow microphone, or type.';
        };
        mic.addEventListener('click', function () {
          rec.lang = locales[langSel.value] || 'en-US';
          try { rec.start(); mic.classList.add('listening'); if (status) status.textContent = 'Listening… speak now.'; } catch (e) { /* already listening */ }
        });
      }
    }
    if ('speechSynthesis' in window) speechSynthesis.getVoices();

    /* booking */
    var form = el(root, '.ll-booking');
    function syncPhone() {
      if (!form) return;
      var phone = form.elements.phone, d = dial[countrySel.value] || '';
      if (d && (!phone.value || /^[+][0-9]{1,4}$/.test(phone.value))) phone.value = d;
    }
    countrySel.addEventListener('change', syncPhone);
    if (form) {
      var place = form.elements.location_type, addrLabel = el(root, '.ll-addr-label');
      place.addEventListener('change', function () {
        addrLabel.textContent = place.value === 'home'
          ? 'Your home address (required) / Votre adresse (requise)'
          : 'Laboratory address / Adresse du laboratoire';
      });
      form.addEventListener('submit', function (ev) {
        ev.preventDefault();
        var out = el(root, '.ll-book-result');
        var f = form.elements;
        var payload = {
          full_name: f.full_name.value.trim(), phone: f.phone.value.trim(),
          email: f.email.value.trim(), test_id: f.test_id.value,
          datetime: f.datetime.value, location_type: place.value,
          address: place.value === 'home' ? f.address.value.trim() : '',
          lab_address: place.value === 'lab' ? (f.address.value.trim() || cfg.labAddress || cfg.labName || '') : '',
          country: countrySel.value, consent: f.consent.checked
        };
        out.textContent = 'Booking…';
        api('/bookings', { method: 'POST', body: JSON.stringify(payload) }).then(function (d) {
          out.innerHTML = '';
          var box = document.createElement('div'); box.className = 'll-msg agent';
          var lines = [
            '✅ Booked. Reference ' + d.ref,
            'Verification code (keep private, needed to delete): ' + d.verification_code,
            d.confirmation_message || ''
          ];
          lines.forEach(function (line) {
            var p = document.createElement('p'); p.textContent = line; box.appendChild(p);
          });
          if (d.ics_url) {
            var a = document.createElement('a'); a.href = d.ics_url; a.textContent = '⬇️ Download calendar file (.ics)';
            box.appendChild(a); box.appendChild(document.createTextNode('  '));
          }
          if (d.google_calendar_url) {
            var g = document.createElement('a');
            g.href = d.google_calendar_url; g.target = '_blank'; g.rel = 'noopener';
            g.textContent = '📅 Add to Google Calendar';
            box.appendChild(g);
          }
          var note = document.createElement('p');
          note.textContent = 'Calendar event contains no name, phone or address.';
          box.appendChild(note); out.appendChild(box);
          var del = el(root, '.ll-delete');
          if (del) del.elements.ref.value = d.ref;
        }).catch(function (e) { out.textContent = '⚠️ ' + e.message; });
      });
    }
    var delForm = el(root, '.ll-delete');
    if (delForm) delForm.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var out = el(root, '.ll-del-result');
      api('/bookings/delete', {
        method: 'POST',
        body: JSON.stringify({ ref: delForm.elements.ref.value.trim(), code: delForm.elements.code.value.trim() })
      }).then(function () {
        out.textContent = '✅ Your booking and personal details have been deleted.';
      }).catch(function (e) { out.textContent = '⚠️ ' + e.message; });
    });
  }

  function boot() { els(document, '.lablink-widget').forEach(init); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
