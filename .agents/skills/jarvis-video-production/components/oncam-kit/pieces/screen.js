/* screen + outline + chip: a REAL capture (web page, paper, app) with the part being discussed outlined in
   gold and named by a chip. The capture is never redrawn or retyped; the kit only frames it and draws over it.
   Kit.screen(tl, t0, t1, slot, {
     src: 'assets/A03-arxiv.png', size: [2560, 3200],      // the capture and its pixel size (tools/capture-page.py prints both)
     kicker: 'arxiv.org',                                   // small source label above the screen
     views: [{x:0, y:0, w:2560}, {on:'the abstract', x:300, y:520, w:1700}],   // what part is in view: source px; w = width shown
     marks: [{on:'attention', rect:[x, y, w, h], chip:'PREPRINT · arXiv 1706.03762', chipAt:'above', until:9}]  // rect in source px
   })
   chipAt: 'above' (default) | 'below' | 'side' (outside, to the right) | 'right' (inside the outline, right end) |
   'corner' (inside, bottom right).
   Pick the place where the chip covers nothing the viewer needs to read: never put a label over the evidence.
   Rects come from a measurement (capture-page.py --select), never by eye. An outline stays on until the cue ends
   unless it has `until`. A screen RECORDING: put <video class="clip" ...> in the graphic file and leave out src. */
Kit.screen = function(tl, t0, t1, slot, o){
  var K = Kit, held = slot.querySelector('video,img'), r = K.root(slot, 'screen'), top = o.kicker ? 56 : 0;
  if (o.kicker) K.el('div', 'kick lab', r, o.kicker);
  var vp = K.el('div', 'vp', r); vp.style.top = top + 'px';
  var vw = r.W, page = K.el('div', 'page', vp), media = held;
  if (o.src) { media = K.el('img', '', null); media.src = o.src; }
  if (media) { media.style.width = o.size[0] + 'px'; media.style.height = o.size[1] + 'px'; page.appendChild(media); }
  page.style.width = o.size[0] + 'px'; page.style.height = o.size[1] + 'px';
  function tf(v){ var s = vw / v.w; return {scale:s, x:-v.x * s, y:-v.y * s}; }
  var views = (o.views && o.views.length ? o.views : [{x:0, y:0, w:o.size[0]}]).map(function(v){ return Object.assign({}, v); });
  gsap.set(page, tf(views[0])); views[0].t = t0;
  var fit = Math.min.apply(null, views.map(function(v){ return (o.size[1] - v.y) * vw / v.w; }));
  if (fit < r.H - top) vp.style.bottom = (r.H - top - fit) + 'px';      // never show empty space under the capture
  var wv = K.clock(t0, t1, views.length - 1);
  views.slice(1).forEach(function(v){
    v.t = wv(v.on);
    tl.to(page, Object.assign({duration:v.dur || 1.0, ease:'power2.inOut'}, tf(v)), v.t);
  });
  function viewAt(t){ var cur = views[0]; views.forEach(function(v){ if (v.t <= t + 0.01) cur = v; }); return cur; }
  var marks = o.marks || [], wm = K.clock(t0, t1, marks.length), els = [];
  marks.forEach(function(m){
    var t = wm(m.on), v = viewAt(t), s = vw / v.w, u = 1 / s, pad = 8 * u;
    var e = K.el('div', 'mark', page);
    e.style.left = (m.rect[0] - pad) + 'px'; e.style.top = (m.rect[1] - pad) + 'px';
    e.style.width = (m.rect[2] + 2 * pad) + 'px'; e.style.height = (m.rect[3] + 2 * pad) + 'px';
    e.style.borderWidth = (5 * u) + 'px'; e.style.borderRadius = (10 * u) + 'px';
    var g = K.el('div', 'glow', e);
    g.style.inset = (-5 * u) + 'px';
    g.style.boxShadow = '0 0 ' + (30 * u) + 'px ' + (6 * u) + 'px rgba(224,164,58,.75)';
    if (m.chip) {
      var c = K.el('div', 'chip', e, m.chip), at = m.chipAt || ((m.rect[1] - v.y) * s > 80 ? 'above' : 'below');
      if (at === 'side') { c.style.left = 'calc(100% + ' + (12 * u) + 'px)'; c.style.top = '0'; gsap.set(c, {scale:u, transformOrigin:'0 0'}); }
      else if (at === 'right' || at === 'corner') {
        c.style.left = 'auto'; c.style.right = (8 * u) + 'px';
        if (at === 'right') { c.style.top = '50%'; gsap.set(c, {scale:u, yPercent:-50, transformOrigin:'100% 50%'}); }
        else { c.style.bottom = (8 * u) + 'px'; gsap.set(c, {scale:u, transformOrigin:'100% 100%'}); }
      } else {
        var right = (m.rect[0] - v.x) * s + m.chip.length * 23 + 40 > vw;
        c.style[at === 'above' ? 'bottom' : 'top'] = 'calc(100% + ' + (10 * u) + 'px)';
        if (right) { c.style.left = 'auto'; c.style.right = '0'; }
        gsap.set(c, {scale:u, transformOrigin:(right ? '100% ' : '0 ') + (at === 'above' ? '100%' : '0')});
      }
    }
    gsap.set(e, {scale:1.06});
    tl.to(e, {opacity:1, scale:1, duration:.35, ease:'power2.out'}, t);
    els.push({e:e, g:g, t:t, until:m.until});
  });
  els.forEach(function(M, k){
    var off = M.until === undefined ? null : K.clock(t0, t1, 1)(M.until);
    var nxt = k + 1 < els.length ? els[k + 1].t : t1;
    K.pulse(tl, M.g, {opacity:1}, M.t + 0.4, Math.min(nxt, off === null ? t1 : off) - 0.1, 0.8);
    if (off !== null) tl.to(M.e, {opacity:0, duration:.3}, off);
  });
};
