/* dot grid: counts and proportions. An empty grid, then groups fill in as they are named, each with a
   legend row whose number counts up; single cells can then flip (the two that were flagged).
   Kit.dotGrid(tl, t0, t1, slot, {
     title: '44 CARDS, CHECKED BY A SECOND MODEL', count: 44, cols: 11, shape: 'box'|'dot', unit: '■ = 1 evidence card',
     groups: [{n:21, label:'agree', tone:'teal', on:'twenty one'}, {n:22, label:'minor issues', tone:'gold', on:'twenty two'}, ...],
     flips:  [{i:12, on:'two of them', tone:'red'}, {i:30, on:1.5}],     // i = cell number, from 0
     flipLabel: 'flagged as a wrong number'                               // adds a legend row that counts the flips
   })
   Tones: gold, teal, cream, red (red only for something wrong). */
Kit.dotGrid = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'dots'), top = o.title ? 76 : 0, bot = o.unit ? 52 : 0;
  if (o.title) K.el('div', 'head lab', r, o.title);
  if (o.unit) K.el('div', 'unit', r, o.unit);
  var groups = o.groups || [], flips = o.flips || [], legN = groups.length + (o.flipLabel ? 1 : 0);
  var cols = o.cols || Math.ceil(Math.sqrt(o.count * 1.6)), rows = Math.ceil(o.count / cols);
  var lw = legN ? Math.min(560, r.W * 0.4) : 0, gw = r.W - lw - (lw ? 56 : 0), gh = r.H - top - bot;
  var pitch = Math.min(gw / cols, gh / rows, 112), size = pitch * 0.76;
  var gy = top + (gh - rows * pitch) / 2, cells = [];
  for (var i = 0; i < o.count; i++) {
    var c = K.el('div', 'cell', r);
    c.style.left = ((i % cols) * pitch) + 'px'; c.style.top = (gy + Math.floor(i / cols) * pitch) + 'px';
    c.style.width = c.style.height = size + 'px'; c.style.borderRadius = o.shape === 'dot' ? '50%' : (size * 0.16) + 'px';
    cells.push({e:c, b:K.el('b', '', c), u:K.el('u', '', c)});
    tl.to(c, {opacity:1, duration:.2}, t0 + 0.25 + i * (0.6 / o.count));
  }
  var when = K.clock(t0, t1, groups.length + flips.length), lh = 122, ly = top + (gh - legN * lh) / 2, at = 0, last = null;
  function legend(k, tone, n, label, t, dur){
    var L = K.el('div', 'leg', r); L.style.left = (r.W - lw) + 'px'; L.style.top = (ly + k * lh) + 'px'; L.style.height = lh + 'px';
    var sw = K.el('div', 'sw', L); sw.style.background = K.tone[tone];
    var num = K.el('div', 'num', L, '0'); num.style.color = K.tone[tone];
    var tx = K.el('div', 'tx', L, label); tx.style.maxWidth = (lw - 190) + 'px';
    tl.to(L, {opacity:1, duration:.25}, t);
    if (dur) tl.to(num, {textContent:n, snap:{textContent:1}, duration:dur, ease:'none'}, t);
    return {sw:sw, num:num};
  }
  groups.forEach(function(g, k){
    var t = Math.max(when(g.on), t0 + 0.9), step = Math.min(0.045, 0.9 / g.n);
    for (var j = 0; j < g.n && at + j < o.count; j++) {
      cells[at + j].b.style.background = K.tone[g.tone || 'gold'];
      tl.to(cells[at + j].b, {opacity:1, duration:.18}, t + j * step);
    }
    var L = legend(k, g.tone || 'gold', g.n, g.label, t, Math.max(0.2, g.n * step));
    if (last) K.pulse(tl, last.sw, {scale:1.25}, last.t + 0.9, t - 0.1, 0.7);
    last = {sw:L.sw, t:t}; at += g.n;
  });
  var fl = null, tf0 = null;
  flips.forEach(function(f, k){
    var t = when(f.on), C = cells[f.i], tone = K.tone[f.tone || 'red'];
    if (tf0 === null) { tf0 = t; if (last) K.pulse(tl, last.sw, {scale:1.25}, last.t + 0.9, t - 0.1, 0.7); last = null;
      if (o.flipLabel) fl = legend(groups.length, f.tone || 'red', flips.length, o.flipLabel, t, 0); }
    C.u.style.borderColor = tone;
    tl.to(C.b, {backgroundColor:tone, opacity:1, duration:.2}, t);
    tl.to(C.e, {scale:1.3, duration:.15, yoyo:true, repeat:1}, t);
    tl.to(C.u, {opacity:1, duration:.2}, t + 0.1);
    if (fl) tl.set(fl.num, {textContent:String(k + 1)}, t);
    K.pulse(tl, C.u, {opacity:.25}, t + 0.6, t1 - 0.1, 0.7);
  });
  if (last) K.pulse(tl, last.sw, {scale:1.25}, last.t + 0.9, t1 - 0.1, 0.7);
};
