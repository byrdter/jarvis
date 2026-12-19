/* chip pills: short labels popping in beside a thing, one at a time.
   Kit.chips(tl, t0, t1, slot, {
     x: 60, y: 14, step: 15,                 // where the stack starts and how far apart, in percent of the slot
     items: [{text:'8 of 8', on:'eight of eight', tone:'gold'|'cream'|'teal'|'line', x:.., y:..}]   // x,y place one chip freely
   })
   Use it in the same slot as another piece (a folder tree, a screen) to label what it shows. */
Kit.chips = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'chips'), when = K.clock(t0, t1, o.items.length), els = [];
  var x0 = o.x === undefined ? 60 : o.x, y0 = o.y === undefined ? 14 : o.y, step = o.step || 15;
  o.items.forEach(function(it, i){
    var c = K.el('div', 'chip ' + (it.tone || 'gold'), r), dot = K.el('i', '', c); K.el('span', '', c, it.text);
    c.style.left = (it.x === undefined ? x0 : it.x) + '%'; c.style.top = (it.y === undefined ? y0 + i * step : it.y) + '%';
    gsap.set(c, {scale:.6, transformOrigin:'0 50%'});
    var t = when(it.on);
    tl.to(c, {opacity:1, scale:1, duration:.35, ease:'back.out(2)'}, t);
    els.push({d:dot, t:t});
  });
  els.forEach(function(E, k){
    K.pulse(tl, E.d, {scale:1.7}, E.t + 0.45, (k + 1 < els.length ? els[k + 1].t : t1) - 0.1, 0.7);
  });
};
