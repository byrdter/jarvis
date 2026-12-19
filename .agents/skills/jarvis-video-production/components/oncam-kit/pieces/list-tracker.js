/* numbered list tracker: walking through N items; the current one is gold, finished ones get a teal check.
   Kit.listTracker(tl, t0, t1, slot, {
     title: 'THE THREE CHECKS',
     items: [{text:'Claude extracts', sub:'one card per claim', on:'first'}, ...],
     reveal: true,        // rows appear as they are named (default: all rows shown dim from the start)
     marks: 'checks'      // a checklist that ticks as each is named, instead of numbers
   })
   Up to 7 items; `sub` lines are dropped when there is no room for them at 28 px. */
Kit.listTracker = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'list'), n = o.items.length, top = o.title ? 76 : 0;
  if (o.title) K.el('div', 'head lab', r, o.title);
  var rh = Math.min(150, (r.H - top) / n), subs = rh >= 96, checks = o.marks === 'checks', big = rh >= 130;
  top += (r.H - top - n * rh) / 2;                 // few items: the block sits in the middle of the slot
  var when = K.clock(t0, t1, n);
  var rows = o.items.map(function(it, i){
    var row = K.el('div', 'row', r); row.style.top = (top + i * rh) + 'px'; row.style.height = rh + 'px';
    var bg = K.el('div', 'bg', row), badge = K.el('div', 'badge', row), num = K.el('span', '', badge, checks ? '' : String(i + 1));
    var ck = K.el('div', 'ck', badge), tx = K.el('div', 'tx', row);
    var t1e = K.el('div', 't1', tx, it.text); if (big) t1e.style.fontSize = '42px';
    if (it.sub && subs) { var t2e = K.el('div', 't2', tx, it.sub); if (big) t2e.style.fontSize = '30px'; }
    if (!o.reveal) tl.to(row, {opacity:.5, duration:.3}, t0 + 0.25 + i * 0.06);
    return {row:row, bg:bg, badge:badge, num:num, ck:ck, t:when(it.on)};
  });
  function done(R, t){
    tl.to(R.badge, {backgroundColor:K.tone.teal, borderColor:K.tone.teal, duration:.25}, t);
    tl.to(R.num, {opacity:0, duration:.15}, t);
    tl.to(R.ck, {opacity:1, duration:.2}, t + 0.1);
  }
  rows.forEach(function(R, k){
    var nxt = k + 1 < rows.length ? rows[k + 1].t : t1;
    if (o.reveal) gsap.set(R.row, {x:-18});
    tl.to(R.row, {opacity:1, x:0, duration:.3}, R.t);
    tl.to(R.bg, {opacity:1, duration:.25}, R.t);
    if (checks) done(R, R.t);
    else tl.to(R.badge, {backgroundColor:K.tone.gold, borderColor:K.tone.gold, color:K.tone.navy, duration:.25}, R.t);
    K.pulse(tl, R.bg, {opacity:.4}, R.t + 0.5, nxt - 0.1);
    if (k + 1 < rows.length) { tl.to(R.bg, {opacity:0, duration:.3}, nxt); if (!checks) done(R, nxt); }
  });
};
