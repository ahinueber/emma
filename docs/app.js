// Interaktion: Menü, Filter, Maßnahmen, HANPP-Regler, Quiz, Begriffe, Bild-Zoom.
// Alle Inhalte stehen schon im HTML – ohne JavaScript bleibt die Seite lesbar.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

// Menü (mobil auf/zu) und aktiver Menüpunkt
const menuBtn = $('.menu-btn'), nav = $('#menu');
menuBtn.addEventListener('click', () => {
  const offen = nav.classList.toggle('offen');
  menuBtn.setAttribute('aria-expanded', offen);
});
$$('#menu a').forEach(a => a.addEventListener('click', () => { nav.classList.remove('offen'); menuBtn.setAttribute('aria-expanded', false); }));
const links = Object.fromEntries($$('#menu a').map(a => [a.hash.slice(1), a]));
const io = new IntersectionObserver(entries => entries.forEach(en => {
  if (en.isIntersecting && links[en.target.id]) {
    $$('#menu a').forEach(a => a.classList.remove('aktiv'));
    links[en.target.id].classList.add('aktiv');
  }
}), { rootMargin: '-40% 0px -55% 0px' });
$$('main > section').forEach(s => io.observe(s));

// Filter der Grenzen-Karten
function setFilter(f) {
  $$('.filter [data-filter]').forEach(b => b.setAttribute('aria-pressed', b.dataset.filter === f));
  $$('.karte').forEach(k => k.classList.toggle('versteckt', f !== 'alle' && !f.split('-').includes(k.dataset.filter)));
}
$$('.filter [data-filter]').forEach(b => b.addEventListener('click', () => setFilter(b.dataset.filter)));
$$('[data-setfilter]').forEach(a => a.addEventListener('click', () => setFilter(a.dataset.setfilter)));
$('#alle-auf').addEventListener('click', e => {
  const auf = e.target.textContent.startsWith('Alle Details auf');
  $$('.karte details').forEach(d => d.open = auf);
  e.target.textContent = auf ? 'Alle Details zuklappen' : 'Alle Details aufklappen';
});
// Sprung auf eine gefilterte Karte: Filter zurücksetzen
addEventListener('hashchange', () => { const k = $(location.hash); if (k?.classList.contains('versteckt')) setFilter('alle'); });

// Maßnahmen → betroffene Grenzen hervorheben
$$('.m-btn').forEach(b => b.addEventListener('click', () => {
  const an = b.getAttribute('aria-pressed') !== 'true';
  $$('.m-btn').forEach(x => x.setAttribute('aria-pressed', false));
  b.setAttribute('aria-pressed', an);
  const nrs = an ? b.dataset.grenzen.split(',') : [];
  $('.chips').classList.toggle('aktiv', an);
  $$('.chip').forEach(c => c.classList.toggle('an', nrs.includes(c.dataset.nr)));
}));

// HANPP-Regler
const regler = $('#hanpp-regler');
function hanpp() {
  const v = +regler.value;
  $('#hanpp-wert').textContent = v + ' %';
  $$('.waffel span').forEach((c, i) => {
    c.className = i >= v ? 'w-natur' : i < 10 ? 'w-sicher' : i < 20 ? 'w-risiko' : 'w-hoch';
  });
  $('#hanpp-text').textContent = v <= 10 ? `${v} von 100: im sicheren Bereich (Grenzwert 10 %).`
    : v < 20 ? `${v} von 100: Grenze überschritten, Zone zunehmenden Risikos.`
    : `${v} von 100: Hochrisikozone (ab 20 %). Heute liegen wir bei 21–30 %.`;
}
regler.addEventListener('input', hanpp);

// Quiz
const form = $('#quiz-form');
form.addEventListener('submit', ev => {
  ev.preventDefault();
  let punkte = 0;
  const fragen = $$('.frage', form);
  fragen.forEach(f => {
    const wahl = $('input:checked', f);
    const ok = wahl && wahl.value === f.dataset.richtig;
    punkte += ok;
    f.classList.toggle('richtig', !!ok);
    f.classList.toggle('falsch', !ok);
    $('.aufloesung', f).hidden = false;
  });
  $('#quiz-ergebnis').textContent = `${punkte} von ${fragen.length} richtig` + (punkte === fragen.length ? ' – super! 🌍' : '');
});
form.addEventListener('reset', () => {
  $$('.frage', form).forEach(f => { f.classList.remove('richtig', 'falsch'); $('.aufloesung', f).hidden = true; });
  $('#quiz-ergebnis').textContent = '';
});

// Begriffe durchsuchen
$('#begriff-suche').addEventListener('input', e => {
  const q = e.target.value.trim().toLowerCase();
  $$('.begriff').forEach(b => b.classList.toggle('versteckt', q && !b.textContent.toLowerCase().includes(q)));
});

// Zeitungsartikel vergrößern
const box = $('#lightbox');
$$('.zoom').forEach(b => b.addEventListener('click', () => {
  $('img', box).src = b.dataset.src;
  $('img', box).alt = $('img', b).alt;
  box.showModal();
}));
box.addEventListener('click', () => box.close());
