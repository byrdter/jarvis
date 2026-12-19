/* ghost placeholders: dashed boxes that show what is coming, each filling in as it is named.
   Kit.ghosts(tl, t0, t1, slot, {
     title: 'ONE EVIDENCE CARD', cols: 3,
     items: [{label:'Claim', value:'Mobile money raised savings', sub:'in the paper\'s own words', on:'the claim'}, ...]
   })
   The label is visible from the start (dim); value and sub appear when the box fills. Up to 8 boxes. */
Kit.ghosts = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'ghosts'), n = o.items.length, top = o.title ? 76 : 0, gap = 28;
  if (o.title) K.el('div', 'head lab', r, o.title);
  var cols = o.cols || (n <= 4 ? n : Math.ceil(n / 2)), rows = Math.ceil(n / cols);
  var bw = (r.W - (cols - 1) * gap) / cols, bh = Math.min((r.H - top - (rows - 1) * gap) / rows, o.maxH || 330);
  var y0 = top + (r.H - top - (rows * bh + (rows - 1) * gap)) / 2, when = K.clock(t0, t1, n), bs = [];
  o.items.forEach(function(it, i){
    var b = K.el('div', 'box', r);
    b.style.left = ((i % cols) * (bw + gap)) + 'px'; b.style.top = (y0 + Math.floor(i / cols) * (bh + gap)) + 'px';
    b.style.width = bw + 'px'; b.style.height = bh + 'px';
    K.el('div', 'dash', b); var fill = K.el('div', 'fill', b), g = K.el('div', 'glow', b), inn = K.el('div', 'in', b);
    var k = K.el('div', 'k', inn, it.label), v = K.el('div', 'v', inn, it.value || ''), s = it.sub ? K.el('div', 's', inn, it.sub) : null;
    tl.to(b, {opacity:1, duration:.3}, t0 + 0.25 + i * 0.07);
    bs.push({fill:fill, g:g, k:k, v:v, s:s, t:Math.max(when(it.on), t0 + 0.7)});
  });
  bs.forEach(function(B, i){
    var nxt = i + 1 < bs.length ? bs[i + 1].t : t1;
    gsap.set(B.v, {y:12});
    tl.to(B.fill, {opacity:1, duration:.3}, B.t);
    tl.to(B.k, {color:K.tone.gold, duration:.3}, B.t);
    tl.to(B.v, {opacity:1, y:0, duration:.3}, B.t + 0.1);
    if (B.s) tl.to(B.s, {opacity:1, duration:.3}, B.t + 0.2);
    K.pulse(tl, B.g, {opacity:.7}, B.t + 0.5, nxt - 0.1);
    if (i + 1 < bs.length) tl.to(B.fill, {borderColor:'rgba(243,234,216,.45)', duration:.3}, nxt);
  });
};
