/* timeline: dates in order. The axis draws in, then each tick, date and label lands as it is named.
   Kit.timeline(tl, t0, t1, slot, {
     title: 'WHAT WAS MEASURED, AND WHEN',
     events: [{date:'2020', label:'platform status', on:'in 2020'},
              {date:'?', label:'launch date: not in the data', missing:true, on:'no launch dates'}]    // 2 to 5
   })
   `missing:true` draws a hollow dashed dot: something the record does not have. */
Kit.timeline = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'time'), n = o.events.length, top = o.title ? 76 : 0;
  if (o.title) K.el('div', 'head lab', r, o.title);
  var ay = top + (r.H - top) * 0.5, cw = r.W / n, when = K.clock(t0, t1, n), evs = [];
  var axis = K.el('div', 'axis', r); axis.style.top = (ay - 2) + 'px';
  tl.to(axis, {scaleX:1, duration:.7, ease:'power2.inOut'}, t0 + 0.25);
  o.events.forEach(function(d, i){
    var e = K.el('div', 'ev' + (d.missing ? ' missing' : ''), r);
    e.style.left = ((i + 0.5) * cw) + 'px'; e.style.top = ay + 'px';
    var tick = K.el('div', 'tick', e); tick.style.top = '-64px'; tick.style.height = '64px';
    var dot = K.el('div', 'dot', e); dot.style.top = '-15px';
    var date = K.el('div', 'date', e, d.date); date.style.top = '-158px';
    var what = K.el('div', 'what', e, d.label); what.style.top = '40px'; what.style.width = (cw - 28) + 'px';
    gsap.set(tick, {scaleY:0}); gsap.set(dot, {scale:.3});
    evs.push({e:e, tick:tick, dot:dot, date:date, t:Math.max(when(d.on), t0 + 0.8), missing:d.missing});
  });
  evs.sort(function(a, b){ return a.t - b.t; });          // the axis keeps the listed order; the highlight follows the words
  evs.forEach(function(E, k){
    var nxt = k + 1 < evs.length ? evs[k + 1].t : t1;
    tl.to(E.e, {opacity:1, duration:.2}, E.t);
    tl.to(E.tick, {scaleY:1, duration:.3, ease:'power2.out'}, E.t);
    tl.to(E.dot, {scale:1, duration:.3, ease:'back.out(3)'}, E.t + 0.1);
    if (!E.missing) tl.to(E.dot, {backgroundColor:K.tone.gold, duration:.2}, E.t + 0.1);
    tl.to(E.date, {color:K.tone.gold, duration:.2}, E.t);
    K.pulse(tl, E.dot, {scale:1.3}, E.t + 0.5, nxt - 0.1, 0.7);
    if (k + 1 < evs.length) {
      tl.to(E.date, {color:K.tone.cream, duration:.3}, nxt);
      if (!E.missing) tl.to(E.dot, {backgroundColor:K.tone.cream, duration:.3}, nxt);
    }
  });
};
