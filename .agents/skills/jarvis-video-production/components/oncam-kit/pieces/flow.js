/* flow diagram: A → B → C with a moving packet. Each node lights as it is named; a gold packet runs down the
   arrow into it; once every node is lit the packet keeps running the whole route until the cue ends.
   Kit.flow(tl, t0, t1, slot, {
     nodes: [{label:'Extract', sub:'Claude reads the paper', on:'extracts'}, ...],     // 2 to 5
     loop: {label:'the human reads the flags', on:'and back'}    // optional: a dashed return path (side by side only)
   })
   Nodes sit side by side when there is room, and stack top to bottom in a narrow slot (SPLIT). */
Kit.flow = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'flow'), n = o.nodes.length, gap = 78;
  var nw = (r.W - (n - 1) * gap) / n, down = nw < 236, nh, x0 = 0, y0;
  var hasSub = o.nodes.some(function(d){ return d.sub; });
  if (down) { gap = 54; nw = Math.min(r.W, 760); x0 = (r.W - nw) / 2; nh = Math.min(hasSub ? 150 : 110, (r.H - (n - 1) * gap) / n);
    y0 = (r.H - (n * nh + (n - 1) * gap)) / 2; }
  else { nh = hasSub ? 270 : 170; y0 = (r.H - nh) / 2 - (o.loop ? 50 : 0); }
  var when = K.clock(t0, t1, n + (o.loop ? 1 : 0)), nodes = [], segs = [];
  o.nodes.forEach(function(d, i){
    var e = K.el('div', 'node', r), x = down ? x0 : i * (nw + gap), y = down ? y0 + i * (nh + gap) : y0;
    e.style.left = x + 'px'; e.style.top = y + 'px'; e.style.width = nw + 'px'; e.style.height = nh + 'px';
    var g = K.el('div', 'glow', e);
    K.el('div', 'n', e, String(i + 1)); var le = K.el('div', 'l', e, d.label); if (!down && nw >= 340) le.style.fontSize = '42px';
    if (d.sub && (!down || nh >= 140)) K.el('div', 's', e, d.sub);
    tl.to(e, {opacity:.5, duration:.3}, t0 + 0.25 + i * 0.08);
    nodes.push({e:e, g:g, x:x, y:y, t:when(d.on)});
    if (i > 0) {
      var p = nodes[i - 1], s = K.el('div', 'seg', r), fill = K.el('b', '', s), h = K.el('div', 'head', r), a, b;
      if (down) { a = {x:x0 + nw / 2, y:p.y + nh + 8}; b = {x:a.x, y:y - 8};
        s.style.left = (a.x - 2) + 'px'; s.style.top = a.y + 'px'; s.style.width = '4px'; s.style.height = (b.y - a.y - 12) + 'px';
        h.style.left = (a.x - 11) + 'px'; h.style.top = (b.y - 14) + 'px'; h.style.borderTopColor = K.tone.cream; gsap.set(fill, {scaleY:0}); }
      else { a = {x:p.x + nw + 8, y:y0 + nh / 2}; b = {x:x - 8, y:a.y};
        s.style.left = a.x + 'px'; s.style.top = (a.y - 2) + 'px'; s.style.height = '4px'; s.style.width = (b.x - a.x - 12) + 'px';
        h.style.left = (b.x - 14) + 'px'; h.style.top = (a.y - 11) + 'px'; h.style.borderLeftColor = K.tone.cream; gsap.set(fill, {scaleX:0}); }
      tl.to(s, {opacity:1, duration:.3}, t0 + 0.3);
      segs.push({a:a, b:b, fill:fill, head:h});
    }
  });
  var pkt = K.el('div', 'pkt', r);
  function run(a, b, t, d){                      // the packet travels a → b, arriving at t + d
    tl.set(pkt, {x:a.x, y:a.y, scale:1}, t);
    tl.to(pkt, {opacity:1, duration:.1}, t);
    tl.to(pkt, {x:b.x, y:b.y, duration:d, ease:'power1.inOut'}, t);
    tl.to(pkt, {opacity:0, scale:.3, duration:.12}, t + d);
  }
  nodes.forEach(function(N, i){
    var nxt = i + 1 < n ? nodes[i + 1].t : t1;
    if (i > 0) {
      var S = segs[i - 1], d = Math.min(0.5, Math.max(0.2, N.t - nodes[i - 1].t - 0.3));
      run(S.a, S.b, N.t - d, d);
      tl.to(S.fill, down ? {scaleY:1, duration:d, ease:'none'} : {scaleX:1, duration:d, ease:'none'}, N.t - d);
      tl.to(S.head, {opacity:1, borderLeftColor:down ? 'transparent' : K.tone.gold, borderTopColor:down ? K.tone.gold : 'transparent', duration:.2}, N.t);
      tl.to(nodes[i - 1].e, {borderColor:K.tone.teal, duration:.3}, N.t);
    }
    tl.to(N.e, {opacity:1, borderColor:K.tone.gold, duration:.25}, N.t);
    K.pulse(tl, N.g, {opacity:.8}, N.t + 0.3, Math.min(nxt - 0.7, N.t + 60), 0.8);
  });
  var tail = nodes[n - 1].t + 1.0, back = null;
  if (o.loop && !down) {
    var f = nodes[0], l = nodes[n - 1], by = y0 + nh + 12, bh = 78, tb = Math.max(when(o.loop.on), l.t + 0.5);
    var be = K.el('div', 'back', r);
    be.style.left = (f.x + nw / 2) + 'px'; be.style.width = (l.x - f.x) + 'px'; be.style.top = by + 'px'; be.style.height = bh + 'px';
    tl.to(be, {opacity:1, duration:.4}, tb);
    if (o.loop.label) { var bl = K.el('div', 'backlab', r, o.loop.label);
      bl.style.left = (r.W / 2) + 'px'; bl.style.top = (by + bh + 22) + 'px'; gsap.set(bl, {xPercent:-50});
      tl.to(bl, {opacity:1, duration:.4}, tb + 0.2); }
    back = [{x:l.x + nw / 2, y:by}, {x:l.x + nw / 2, y:by + bh}, {x:f.x + nw / 2, y:by + bh}, {x:f.x + nw / 2, y:by}];
    tail = tb + 0.6;
  }
  for (var t = tail; t + 0.2 < t1 - 0.6; ) {      // keep the route alive until the cue ends
    for (var k = 0; k < segs.length && t + 0.5 < t1 - 0.4; k++) { run(segs[k].a, segs[k].b, t, 0.45); t += 0.62; }
    if (back && t + 1.5 < t1 - 0.4) {
      tl.set(pkt, {x:back[0].x, y:back[0].y, scale:1}, t); tl.to(pkt, {opacity:1, duration:.1}, t);
      tl.to(pkt, {y:back[1].y, duration:.25, ease:'none'}, t);
      tl.to(pkt, {x:back[2].x, duration:.8, ease:'none'}, t + 0.25);
      tl.to(pkt, {y:back[3].y, duration:.25, ease:'none'}, t + 1.05);
      tl.to(pkt, {opacity:0, scale:.3, duration:.12}, t + 1.3);
      t += 1.5;
    }
    t += 0.5;
  }
};
