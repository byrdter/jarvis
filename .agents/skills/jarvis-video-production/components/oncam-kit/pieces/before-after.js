/* before / after split: two panels side by side.
   Kit.beforeAfter(tl, t0, t1, slot, {
     mode: 'change' (default: the left dims when the right takes over) | 'versus' (both stay lit, e.g. Keep local / Send to the cloud),
     left:  {label:'BEFORE', title:'One long prompt', items:[{text:'...', on:'...'}]},
     right: {label:'AFTER',  title:'A folder of small files', on:'instead', items:[{text:'...', on:'...'}]}
   })
   Items are named in order: all of the left, then all of the right (or give each a number of seconds). */
Kit.beforeAfter = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'ba'), gap = 36, pw = (r.W - gap) / 2, versus = o.mode === 'versus';
  var sides = [o.left, o.right], total = sides[0].items.length + sides[1].items.length;
  var when = K.clock(t0, t1, total + 1), all = [], tRight = null;
  var tone = versus ? [K.tone.teal, K.tone.gold] : [K.tone.cream, K.tone.gold];
  var pans = sides.map(function(S, k){
    var p = K.el('div', 'pan', r); p.style.left = (k * (pw + gap)) + 'px'; p.style.width = pw + 'px';
    var pill = K.el('div', 'pill', p, S.label); pill.style.color = tone[k];
    if (S.title) K.el('div', 'ttl', p, S.title);
    if (k === 1 && S.on !== undefined) tRight = when(S.on);
    S.items.forEach(function(it, j){
      var e = K.el('div', 'it', p), dot = K.el('i', '', e); K.el('span', '', e, it.text);
      dot.style.color = tone[k];
      var t = when(it.on);
      if (k === 1 && tRight === null) tRight = t;
      if (k === 1) t = Math.max(t, tRight + 0.2);
      gsap.set(e, {x:-14});
      tl.to(e, {opacity:1, x:0, duration:.3}, t);
      all.push({d:dot, t:t});
    });
    return p;
  });
  if (tRight === null) tRight = t0 + 0.4;
  tl.to(pans[0], {opacity:1, duration:.35}, t0 + 0.25);
  if (versus) {
    pans[0].style.borderColor = 'rgba(63,167,160,.7)'; pans[1].style.borderColor = 'rgba(224,164,58,.7)';
    tl.to(pans[1], {opacity:1, duration:.35}, t0 + 0.4);
  } else {
    var mid = K.el('div', 'mid', r, '→'); mid.style.left = (pw + gap / 2) + 'px';
    gsap.set(mid, {scale:.4});
    tl.to(pans[1], {opacity:.4, duration:.35}, t0 + 0.4);
    tl.to(pans[1], {opacity:1, borderColor:K.tone.gold, duration:.35}, tRight);
    tl.to(pans[0], {opacity:.5, duration:.35}, tRight);
    tl.to(mid, {opacity:1, scale:1, duration:.35, ease:'back.out(2)'}, tRight);
  }
  all.sort(function(a, b){ return a.t - b.t; });
  all.forEach(function(D, k){
    K.pulse(tl, D.d, {scale:1.7}, D.t + 0.4, (k + 1 < all.length ? all[k + 1].t : t1) - 0.1, 0.7);
  });
};
