(function () {
  var state = { seed: 4, dim: 1, data: null, lang: 'en' };
  var scene = document.getElementById('scene');
  var canvas = document.getElementById('boxes');
  var overlay = document.getElementById('overlay');
  var handle = document.getElementById('handle');
  var chips = document.getElementById('chips');
  var empty = document.getElementById('empty');

  function i18n() {
    document.documentElement.lang = state.lang;
    document.documentElement.dir = state.lang === 'ar' ? 'rtl' : 'ltr';
    var attr = state.lang === 'ar' ? 'data-ar' : 'data-en';
    [].forEach.call(document.querySelectorAll('[data-en]'), function (el) {
      el.textContent = el.getAttribute(attr);
    });
    document.querySelectorAll('.lang button').forEach(function (b) {
      b.classList.toggle('on', b.dataset.lang === state.lang);
    });
  }

  function draw() {
    if (!state.data) return;
    var d = state.data;
    var ctx = canvas.getContext('2d');
    var sx = canvas.width / d.w, sy = canvas.height / d.h;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = 'rgba(12,14,20,.55)';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    d.found.forEach(function (f) {
      var x = f.box[0] * sx, y = f.box[1] * sy, w = f.box[2] * sx, h = f.box[3] * sy;
      ctx.strokeStyle = '#c8f560';
      ctx.lineWidth = 2.5;
      ctx.strokeRect(x + 1.5, y + 1.5, w - 3, h - 3);
      ctx.font = '600 15px "Kufi", system-ui, sans-serif';
      var label = state.lang === 'ar' ? AR[f.label] || f.label : f.label;
      var tw = ctx.measureText(label).width + 12;
      ctx.fillStyle = '#c8f560';
      ctx.fillRect(x, Math.max(0, y - 22), tw, 20);
      ctx.fillStyle = '#12141c';
      ctx.fillText(label, x + 6, Math.max(14, y - 7));
    });
  }

  function paint() {
    if (!state.data) return;
    var d = state.data;
    document.getElementById('p').textContent = d.score.precision.toFixed(2);
    document.getElementById('r').textContent = d.score.recall.toFixed(2);
    document.getElementById('s').textContent = d.score.shape_accuracy.toFixed(2);
    document.getElementById('ms').textContent = d.ms;
    document.getElementById('counts').textContent = d.score.matched + ' / ' + d.score.truth +
      (state.lang === 'ar' ? ' اتطابقوا' : ' matched') + ', ' + d.score.false_positives +
      (state.lang === 'ar' ? ' زيادة' : ' extra');
    document.getElementById('seed').textContent = d.seed;
    chips.innerHTML = '';
    d.found.forEach(function (f) {
      var li = document.createElement('li');
      var dot = document.createElement('i');
      dot.style.background = colourOf(f.colour);
      li.appendChild(dot);
      li.appendChild(document.createTextNode(state.lang === 'ar' ? AR[f.label] || f.label : f.label));
      chips.appendChild(li);
    });
    empty.hidden = d.found.length > 0;
    draw();
  }

  var AR = { rect: 'مستطيل', circle: 'دايرة', triangle: 'مثلث' };

  function colourOf(name) {
    var map = { red: '#ce4a3a', teal: '#2c8a80', blue: '#345ca8', ochre: '#d69e3e', plum: '#7a4a80', ink: '#222830' };
    return map[name] || '#888';
  }

  function load() {
    chips.innerHTML = '';
    empty.hidden = true;
    document.getElementById('p').textContent = '…';
    document.getElementById('r').textContent = '…';
    document.getElementById('s').textContent = '…';
    fetch('/api/scene?seed=' + state.seed + '&dim=' + state.dim)
      .then(function (r) { return r.json(); })
      .then(function (d) {
        state.data = d;
        scene.src = 'data:image/png;base64,' + d.png;
        scene.onload = paint;
        paint();
      });
  }

  function setReveal(pct) {
    pct = Math.max(3, Math.min(97, pct));
    overlay.style.clipPath = 'inset(0 ' + (100 - pct) + '% 0 0)';
    handle.style.left = pct + '%';
    handle.setAttribute('aria-valuenow', Math.round(pct));
  }

  var dragging = false;
  function fromEvent(e) {
    var box = document.getElementById('frame').getBoundingClientRect();
    var x = e.clientX - box.left;
    setReveal(x / box.width * 100);
  }
  handle.addEventListener('pointerdown', function (e) { dragging = true; handle.setPointerCapture(e.pointerId); e.preventDefault(); });
  document.getElementById('frame').addEventListener('pointerdown', function (e) { dragging = true; fromEvent(e); });
  window.addEventListener('pointermove', function (e) { if (dragging) fromEvent(e); });
  window.addEventListener('pointerup', function () { dragging = false; });
  handle.addEventListener('keydown', function (e) {
    var now = parseFloat(handle.getAttribute('aria-valuenow'));
    if (e.key === 'ArrowLeft') { setReveal(now - 4); e.preventDefault(); }
    if (e.key === 'ArrowRight') { setReveal(now + 4); e.preventDefault(); }
  });

  document.getElementById('prev').addEventListener('click', function () {
    state.seed = state.seed > 1 ? state.seed - 1 : 40; load();
  });
  document.getElementById('next').addEventListener('click', function () {
    state.seed = state.seed < 40 ? state.seed + 1 : 1; load();
  });
  document.querySelectorAll('.lights button').forEach(function (b) {
    b.addEventListener('click', function () {
      state.dim = parseFloat(b.dataset.dim);
      document.querySelectorAll('.lights button').forEach(function (o) { o.classList.toggle('on', o === b); });
      load();
    });
  });
  document.querySelectorAll('.lang button').forEach(function (b) {
    b.addEventListener('click', function () {
      state.lang = b.dataset.lang; i18n(); if (state.data) paint();
    });
  });

  function bench() {
    fetch('/api/results').then(function (r) { return r.json(); }).then(function (res) {
      var c = res.conditions || {};
      var rows = function (obj) {
        return [['precision', obj.precision.toFixed(2)], ['recall', obj.recall.toFixed(2)],
          ['shapes matched', obj.matched + ' / ' + obj.shapes], ['mean ms', obj.mean_ms]].map(function (p) {
            return '<dt>' + p[0] + '</dt><dd>' + p[1] + '</dd>';
          }).join('');
      };
      if (c.daylight) document.getElementById('b1').innerHTML = rows(c.daylight);
      if (c.dim) document.getElementById('b2').innerHTML = rows(c.dim);
    });
  }

  setReveal(50);
  i18n();
  load();
  bench();
})();
