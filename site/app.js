(function () {
  var raw = document.getElementById('convoy-data').textContent;
  var doc = JSON.parse(raw);
  var ORDER = ['الإسماعيلية', 'البحيرة', 'الشرقية', 'الدقهلية'];
  var MONTHS = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];
  var state = { q: '', gov: 'الكل' };

  function todayISO() {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function statusOf(c) {
    if (!c.date_from) return 'unconfirmed';
    var t = todayISO();
    if (c.date_to < t) return 'past';
    if (c.date_from <= t && t <= c.date_to) return 'today';
    return 'upcoming';
  }
  function fmtDate(c) {
    if (!c.date_from) return { d: 'غير مؤكد', m: '' };
    var a = new Date(c.date_from + 'T00:00:00'), b = new Date(c.date_to + 'T00:00:00');
    if (a.getMonth() !== b.getMonth()) {
      return { d: a.getDate() + ' ' + MONTHS[a.getMonth()], m: '– ' + b.getDate() + ' ' + MONTHS[b.getMonth()] };
    }
    var d = a.getDate() === b.getDate() ? String(a.getDate()) : a.getDate() + '–' + b.getDate();
    return { d: d, m: MONTHS[a.getMonth()] };
  }
  function fmtShort(iso) {
    if (!iso) return '';
    var d = new Date(iso + 'T00:00:00');
    return d.getDate() + ' ' + MONTHS[d.getMonth()] + ' ' + d.getFullYear();
  }
  function titleOf(c) {
    if (c.village) return 'قرية ' + c.village;
    if (c.facility) return c.facility;
    if (c.markaz) return 'مركز ' + c.markaz;
    return c.governorate;
  }
  function placeLine(c) {
    var title = titleOf(c), bits = [c.governorate];
    if (c.markaz && title.indexOf(c.markaz) === -1) bits.push('مركز ' + c.markaz);
    if (c.facility && title.indexOf(c.facility) === -1) bits.push(c.facility);
    return bits.join(' · ');
  }
  function match(c) {
    if (state.gov !== 'الكل' && c.governorate !== state.gov) return false;
    if (!state.q) return true;
    var hay = [c.governorate, c.markaz, c.village, c.facility, (c.specialties || []).join(' ')].join(' ');
    return hay.indexOf(state.q) !== -1;
  }
  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }
  function card(c) {
    var st = statusOf(c);
    var box = el('article', 'card' + (st === 'past' ? ' past' : ''));
    var fd = fmtDate(c);
    var date = el('div', 'date');
    var dspan = el('span', 'd', fd.d);
    if (/[0-9]/.test(fd.d)) dspan.setAttribute('dir', 'ltr');
    date.appendChild(dspan);
    if (fd.m) date.appendChild(el('span', 'm', fd.m));
    box.appendChild(date);

    var body = el('div', 'body');
    body.appendChild(el('h3', null, titleOf(c)));
    body.appendChild(el('p', 'place', placeLine(c) + (c.place_note ? ' · ' + c.place_note : '')));

    if (c.specialties && c.specialties.length) {
      var ul = el('ul', 'tags');
      c.specialties.forEach(function (s) { ul.appendChild(el('li', null, s)); });
      body.appendChild(ul);
    } else {
      body.appendChild(el('p', 'place', 'التخصصات غير مذكورة في الخبر'));
    }

    var src = el('p', 'src');
    src.appendChild(document.createTextNode('المصدر: '));
    var a = el('a', null, c.sources[0].name || 'الخبر');
    a.href = c.sources[0].url;
    a.target = '_blank';
    a.rel = 'noopener';
    src.appendChild(a);
    if (c.sources.length > 1) {
      c.sources.slice(1).forEach(function (s, i) {
        src.appendChild(document.createTextNode(i === c.sources.length - 2 ? ' و' : '، '));
        var a2 = el('a', null, s.name || 'مصدر');
        a2.href = s.url; a2.target = '_blank'; a2.rel = 'noopener';
        src.appendChild(a2);
      });
    }
    src.appendChild(document.createTextNode(' · ' + fmtShort(c.sources[0].published_at)));
    body.appendChild(src);
    box.appendChild(body);

    var labels = { today: 'جارٍ اليوم', upcoming: 'قادم', past: 'انتهت', unconfirmed: 'غير مؤكد' };
    box.appendChild(el('span', 'badge ' + st, labels[st]));
    return box;
  }
  function render() {
    var host = document.getElementById('list');
    host.textContent = '';
    var govs = ORDER.filter(function (g) { return doc.convoys.some(function (c) { return c.governorate === g; }); });
    doc.convoys.forEach(function (c) { if (govs.indexOf(c.governorate) === -1) govs.push(c.governorate); });
    var shown = 0;
    govs.forEach(function (g) {
      var items = doc.convoys.filter(function (c) { return c.governorate === g && match(c); })
        .sort(function (a, b) { return (a.date_from || '9999') < (b.date_from || '9999') ? -1 : 1; });
      if (!items.length) return;
      shown += items.length;
      var h = el('h2', 'gov', g);
      var n = el('span', null, items.length === 1 ? 'قافلة واحدة' : items.length === 2 ? 'قافلتان' : items.length + ' قوافل');
      h.appendChild(n);
      host.appendChild(h);
      items.forEach(function (c) { host.appendChild(card(c)); });
    });
    if (!shown) {
      var p = el('p', 'none', state.q ? 'مفيش نتائج للبحث ده.' : 'مفيش قوافل معلنة للمحافظة دي.');
      host.appendChild(p);
    }
    document.getElementById('count').textContent = shown + ' قافلة معروضة';
  }

  document.querySelectorAll('.chip').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('.chip').forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
      btn.setAttribute('aria-pressed', 'true');
      state.gov = btn.dataset.gov;
      render();
    });
  });
  var input = document.getElementById('q');
  input.addEventListener('input', function () { state.q = input.value.trim(); render(); });
  input.addEventListener('keydown', function (e) { if (e.key === 'Escape') { input.value = ''; state.q = ''; render(); } });
  document.getElementById('stamp').textContent = fmtShort(doc.generated_at);
  render();
})();
