// Interaktion: Menü, Ursachen-Filter, Balken, HANPP-Regler, Quiz, Begriffe, Bild-Zoom.
// Alle Inhalte stehen schon im HTML – ohne JavaScript bleibt die Seite lesbar.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

// Menü (mobil auf/zu) und aktiver Menüpunkt
const menuBtn = $('.menu-btn'), nav = $('#menu');
const menuZu = () => { nav.classList.remove('offen'); menuBtn.setAttribute('aria-expanded', false); };
menuBtn.addEventListener('click', () => menuBtn.setAttribute('aria-expanded', nav.classList.toggle('offen')));
$$('#menu a').forEach(a => a.addEventListener('click', menuZu));
const links = Object.fromEntries($$('#menu a').map(a => [a.hash.slice(1), a]));
const io = new IntersectionObserver(entries => entries.forEach(en => {
  if (en.isIntersecting && links[en.target.id]) {
    $$('#menu a').forEach(a => a.classList.remove('aktiv'));
    links[en.target.id].classList.add('aktiv');
  }
}), { rootMargin: '-40% 0px -55% 0px' });
$$('main > section').forEach(s => io.observe(s));

// Prozent-Balken füllen sich, sobald sie sichtbar werden
const bio = new IntersectionObserver(entries => entries.forEach(en => {
  if (en.isIntersecting) { en.target.classList.add('sichtbar'); bio.unobserve(en.target); }
}), { threshold: 0.4 });
$$('.balken').forEach(b => bio.observe(b));

// Ursachen filtern
$$('[data-art]').forEach(b => b.tagName === 'BUTTON' && b.addEventListener('click', () => {
  const art = b.dataset.art;
  $$('button[data-art]').forEach(x => x.setAttribute('aria-pressed', x === b));
  $$('.ursache').forEach(u => u.classList.toggle('versteckt', art !== 'alle' && u.dataset.art !== art));
}));

// HANPP-Regler
const regler = $('#hanpp-regler');
regler.addEventListener('input', () => {
  const v = +regler.value;
  $('#hanpp-wert').textContent = v + ' %';
  $$('.waffel span').forEach((c, i) => {
    c.className = i >= v ? 'w-natur' : i < 10 ? 'w-sicher' : i < 20 ? 'w-risiko' : 'w-hoch';
  });
  $('#hanpp-text').textContent = v <= 10 ? `${v} von 100: im sicheren Bereich (Grenzwert 10 %).`
    : v < 20 ? `${v} von 100: Grenze überschritten, Zone zunehmenden Risikos.`
    : `${v} von 100: Hochrisikozone (ab 20 %). Heute liegen wir bei 21–30 %.`;
});

// Quiz: sofortige Rückmeldung nach jeder Auswahl
const form = $('#quiz-form');
form.addEventListener('change', ev => {
  if (!ev.target.matches('input[type="radio"]')) return;
  const f = ev.target.closest('.frage');
  const ok = ev.target.value === f.dataset.richtig;
  f.classList.toggle('richtig', ok);
  f.classList.toggle('falsch', !ok);
  const feedback = $('.quiz-feedback', f);
  feedback.hidden = false;
  feedback.textContent = ok
    ? 'Richtig! ' + $('.aufloesung', f).textContent
    : 'Noch nicht richtig. Richtige Antwort: ' + f.dataset.richtigeAntwort + '. ' + $('.aufloesung', f).textContent;
  $('.aufloesung', f).hidden = false;
});
form.addEventListener('submit', ev => {
  ev.preventDefault();
  let punkte = 0;
  const fragen = $$('.frage', form);
  fragen.forEach(f => {
    const wahl = $('input:checked', f);
    const ok = !!wahl && wahl.value === f.dataset.richtig;
    punkte += ok;
    f.classList.toggle('richtig', ok);
    f.classList.toggle('falsch', !ok);
    const feedback = $('.quiz-feedback', f);
    feedback.hidden = false;
    feedback.textContent = ok
      ? 'Richtig! ' + $('.aufloesung', f).textContent
      : 'Richtige Antwort: ' + f.dataset.richtigeAntwort + '. ' + $('.aufloesung', f).textContent;
    $('.aufloesung', f).hidden = false;
  });
  $('#quiz-ergebnis').textContent = `${punkte} von ${fragen.length} richtig` + (punkte === fragen.length ? ' – super! 🌿' : '');
});
form.addEventListener('reset', () => {
  $('.frage', form).forEach(f => {
    f.classList.remove('richtig', 'falsch');
    $('.aufloesung', f).hidden = true;
    $('.quiz-feedback', f).hidden = true;
    $('.quiz-feedback', f).textContent = '';
  });
  $('#quiz-ergebnis').textContent = '';
});

// Begriffe durchsuchen
$('#begriff-suche').addEventListener('input', e => {
  const q = e.target.value.trim().toLowerCase();
  $$('.begriff').forEach(b => b.classList.toggle('versteckt', q && !b.textContent.toLowerCase().includes(q)));
});

// Presse-Fotos vergrößern
const box = $('#lightbox');
$$('.zoom').forEach(b => b.addEventListener('click', () => {
  $('img', box).src = b.dataset.src;
  $('img', box).alt = $('img', b).alt;
  box.showModal();
}));
box.addEventListener('click', () => box.close());
