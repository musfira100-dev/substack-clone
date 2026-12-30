(function () {
  const root = document.documentElement;
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || (($('[name=csrfmiddlewaretoken]') || {}).value) || '';

  /* ---------- Toast ---------- */
  window.toast = function (msg) {
    const box = $('#toasts'); if (!box) return;
    const t = document.createElement('div'); t.className = 'toast'; t.textContent = msg; box.appendChild(t);
    setTimeout(() => { t.style.transition = '.4s'; t.style.opacity = 0; setTimeout(() => t.remove(), 400); }, 2600);
  };
  const post = (url, data) => fetch(url, { method: 'POST', headers: { 'X-CSRFToken': csrf(), 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(data) }).then(r => r.json());

  /* ---------- Theme: accent palette + day/night ---------- */
  function applyTheme() {
    root.dataset.theme = localStorage.getItem('mode') || 'light';
    root.dataset.accent = localStorage.getItem('accent') || root.dataset.defaultAccent || 'orange';
    $$('.dot').forEach(d => d.classList.toggle('active', d.dataset.accent === root.dataset.accent));
  }
  applyTheme();
  $$('.dot').forEach(d => d.addEventListener('click', () => { localStorage.setItem('accent', d.dataset.accent); applyTheme(); toast('Theme: ' + d.dataset.accent); }));
  const modeBtn = $('#mode-toggle');
  if (modeBtn) modeBtn.addEventListener('click', () => {
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('mode', next); applyTheme(); toast(next === 'dark' ? 'Night mode on 🌙' : 'Day mode on ☀️');
  });

  /* ---------- Header shadow + mobile menu ---------- */
  const header = $('.site-header');
  addEventListener('scroll', () => header && header.classList.toggle('scrolled', scrollY > 8), { passive: true });
  const mt = $('.menu-toggle'); if (mt) mt.addEventListener('click', () => $('.main-nav').classList.toggle('open'));

  /* ---------- Scroll reveal ---------- */
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .12 });
  window.observeReveal = (c = document) => $$('.reveal:not(.in)', c).forEach(el => io.observe(el));
  observeReveal();

  /* ---------- Likes / bookmarks (like count saved on server) ---------- */
  const liked = new Set(JSON.parse(localStorage.getItem('liked') || '[]'));
  const saved = new Set(JSON.parse(localStorage.getItem('saved') || '[]'));
  function paintActions(c = document) {
    $$('[data-like]', c).forEach(b => b.classList.toggle('on', liked.has(+b.dataset.like)));
    $$('[data-save]', c).forEach(b => b.classList.toggle('on', saved.has(+b.dataset.save)));
  }
  paintActions();
  document.addEventListener('click', async e => {
    const lk = e.target.closest('[data-like]');
    if (lk) {
      const id = +lk.dataset.like, was = liked.has(id);
      was ? liked.delete(id) : liked.add(id);
      localStorage.setItem('liked', JSON.stringify([...liked]));
      lk.classList.toggle('on', !was); lk.classList.add('pop'); setTimeout(() => lk.classList.remove('pop'), 400);
      const r = await post(`/api/like/${id}/`, { liked: was ? 0 : 1 });
      $$(`[data-like="${id}"] .count`).forEach(s => s.textContent = r.likes.toLocaleString());
    }
    const sv = e.target.closest('[data-save]');
    if (sv) {
      const id = +sv.dataset.save, was = saved.has(id);
      was ? saved.delete(id) : saved.add(id);
      localStorage.setItem('saved', JSON.stringify([...saved]));
      sv.classList.toggle('on', !was); toast(was ? 'Removed from reading list' : 'Saved to reading list');
    }
    const sh = e.target.closest('[data-share]');
    if (sh) {
      const url = sh.dataset.share || location.href;
      if (navigator.share) navigator.share({ title: document.title, url }).catch(() => { });
      else navigator.clipboard.writeText(location.origin + url).then(() => toast('Link copied!'));
    }
    const nl = e.target.closest('[data-note-like]');
    if (nl) {
      const id = nl.dataset.noteLike, on = !nl.classList.contains('on');
      nl.classList.toggle('on', on);
      const r = await post(`/api/note-like/${id}/`, { liked: on ? 1 : 0 });
      $('.count', nl).textContent = r.likes;
    }
  });

  /* ---------- Category pills arrows ---------- */
  $$('[data-scroll]').forEach(b => b.addEventListener('click', () => {
    const t = $(b.dataset.target); if (t) t.scrollBy({ left: +b.dataset.scroll, behavior: 'smooth' });
  }));
  const active = $('.cat.active'); if (active) active.scrollIntoView({ inline: 'center', block: 'nearest' });

  /* ---------- Load more ---------- */
  const lm = $('#load-more');
  if (lm) {
    let page = 2;
    lm.addEventListener('click', async () => {
      lm.disabled = true; lm.textContent = 'Loading…';
      const p = new URLSearchParams({ page, category: lm.dataset.category || '', q: lm.dataset.q || '' });
      const r = await (await fetch('/api/load-more/?' + p)).json();
      const tmp = document.createElement('div'); tmp.innerHTML = r.html;
      [...tmp.children].forEach(c => $('#feed').appendChild(c));
      observeReveal($('#feed')); paintActions($('#feed')); page++;
      if (!r.has_more) lm.parentElement.innerHTML = '<span class="muted sm">✦ You’re all caught up</span>';
      else { lm.disabled = false; lm.textContent = 'Load more stories'; }
    });
  }

  /* ---------- Quick notes ---------- */
  const nf = $('#note-form');
  if (nf) nf.addEventListener('submit', async e => {
    e.preventDefault(); const ta = $('textarea', nf); if (!ta.value.trim()) return;
    const r = await post('/api/note/', { text: ta.value });
    if (r.ok) {
      const d = document.createElement('div'); d.className = 'note reveal in';
      d.innerHTML = `<b>You</b> <span class="muted xs">@you · now</span><p></p>`; $('p', d).textContent = r.text;
      $('#notes-list').prepend(d); ta.value = ''; toast('Note posted');
    }
  });

  /* ---------- Subscribe forms ---------- */
  $$('.subscribe-form').forEach(f => f.addEventListener('submit', async e => {
    e.preventDefault();
    try { const r = await post('/api/subscribe/', { email: $('input', f).value, pub: f.dataset.pub || '' }); toast(r.msg); if (r.ok) f.reset(); }
    catch { toast('Please enter a valid email.'); }
  }));
  $$('[data-sub-toggle]').forEach(b => b.addEventListener('click', () => {
    const on = b.classList.toggle('subscribed');
    b.textContent = on ? 'Subscribed ✓' : 'Subscribe'; b.style.opacity = on ? .75 : 1; toast(on ? 'Subscribed!' : 'Unsubscribed');
  }));

  /* ---------- FAQ accordion ---------- */
  $$('.faq-item').forEach(it => $('.faq-q', it).addEventListener('click', () => {
    const open = it.classList.toggle('open'), a = $('.faq-a', it);
    a.style.maxHeight = open ? a.scrollHeight + 'px' : 0;
  }));

  /* ---------- Earnings calculator ---------- */
  const cs = $('#calc');
  if (cs) {
    const upd = () => {
      const subs = +$('#c-subs').value, conv = +$('#c-conv').value, price = +$('#c-price').value;
      $('#v-subs').textContent = subs.toLocaleString(); $('#v-conv').textContent = conv + '%'; $('#v-price').textContent = '$' + price;
      const paid = Math.round(subs * conv / 100), net = paid * price * 12 * .9;
      $('#v-paid').textContent = paid.toLocaleString();
      const out = $('#v-earn'), from = +out.dataset.v || 0; out.dataset.v = net;
      const t0 = performance.now();
      (function step(t) { const p = Math.min((t - t0) / 400, 1); out.textContent = '$' + Math.round(from + (net - from) * p).toLocaleString(); if (p < 1) requestAnimationFrame(step); })(t0);
    };
    $$('input[type=range]', cs).forEach(i => i.addEventListener('input', upd)); upd();
  }

  /* ---------- Hero audio demo ---------- */
  const hb = $('#hero-audio-btn');
  if (hb) {
    let t = null, pct = 25;
    hb.addEventListener('click', () => {
      if (t) { clearInterval(t); t = null; hb.innerHTML = '▶'; return; }
      hb.innerHTML = '❚❚'; t = setInterval(() => { pct = pct >= 100 ? 0 : pct + 1; $('#hero-audio-progress').style.width = pct + '%'; }, 400);
    });
  }

  /* ---------- Podcast mini-player (simulated progress) ---------- */
  const mp = $('#mini-player');
  if (mp) {
    let timer = null, el = 0, total = 0, speed = 1;
    const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
    const paint = () => { $('#mp-fill').style.width = (el / total * 100) + '%'; $('#mp-time').textContent = fmt(el) + ' / ' + fmt(total); $('#mp-toggle').textContent = timer ? '❚❚' : '▶'; };
    const stop = () => { clearInterval(timer); timer = null; paint(); };
    const run = () => { timer = setInterval(() => { el += speed; if (el >= total) { el = total; stop(); } paint(); }, 1000); paint(); };
    $$('[data-podcast]').forEach(b => b.addEventListener('click', () => {
      total = +b.dataset.sec || 600; el = 0; $('#mp-title').textContent = b.dataset.title; $('#mp-host').textContent = b.dataset.host;
      mp.classList.add('on'); clearInterval(timer); run();
    }));
    $('#mp-toggle').addEventListener('click', () => timer ? stop() : run());
    $('#mp-speed').addEventListener('click', e => { speed = speed === 1 ? 1.5 : speed === 1.5 ? 2 : 1; e.target.textContent = speed + 'x'; });
    $('#mp-close').addEventListener('click', () => { stop(); mp.classList.remove('on'); });
    $('#mp-bar').addEventListener('click', e => { const r = e.currentTarget.getBoundingClientRect(); el = (e.clientX - r.left) / r.width * total; paint(); });
  }

  /* ---------- Article page: progress, font size, read-aloud ---------- */
  const rp = $('#read-progress');
  if (rp) addEventListener('scroll', () => { const h = document.documentElement; rp.style.width = (h.scrollTop / (h.scrollHeight - h.clientHeight) * 100) + '%'; }, { passive: true });
  const prose = $('.prose');
  $$('[data-font]').forEach(b => b.addEventListener('click', () => {
    let fs = +(localStorage.getItem('fs') || 20); fs = Math.max(16, Math.min(28, fs + +b.dataset.font));
    localStorage.setItem('fs', fs); prose.style.setProperty('--fs', fs + 'px');
  }));
  if (prose && localStorage.getItem('fs')) prose.style.setProperty('--fs', localStorage.getItem('fs') + 'px');
  const ra = $('#read-aloud');
  if (ra && 'speechSynthesis' in window) ra.addEventListener('click', () => {
    if (speechSynthesis.speaking) { speechSynthesis.cancel(); ra.textContent = '🔊 Listen'; return; }
    speechSynthesis.speak(new SpeechSynthesisUtterance(prose.innerText)); ra.textContent = '⏹ Stop';
  });
  else if (ra) ra.style.display = 'none';

  /* ---------- Count-up numbers ---------- */
  $$('[data-count]').forEach(el => {
    const end = +el.dataset.count; let n = 0;
    const o = new IntersectionObserver(([e]) => { if (!e.isIntersecting) return; o.disconnect();
      const t0 = performance.now(); (function s(t) { const p = Math.min((t - t0) / 1200, 1); el.textContent = Math.round(end * p).toLocaleString(); if (p < 1) requestAnimationFrame(s); })(t0); });
    o.observe(el);
  });
})();
