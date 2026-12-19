/* card over dimmed screen: dims whatever is in the slot (usually a Kit.screen) and lays a cream card over it
   that says, in our words, what the screen shows. Call it after the piece it covers.
   Kit.card(tl, t0, t1, slot, {
     on: 'what this means', kicker: 'WHAT IT SAYS', title: 'One page tells the model where to go',
     lines: [{text:'Task on the left', on:'on the left'}, ...],
     at: 'center'|'left'|'right', width: 860, top: 56,     // top: px to leave clear (a screen's kicker)
     until: 'back to the page'                              // leave it out and the card stays to the end of the cue
   }) */
Kit.card = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'card'), lines = o.lines || [];
  var when = K.clock(t0, t1, lines.length + 1), tIn = when(o.on);
  var scrim = K.el('div', 'scrim', r); scrim.style.top = (o.top || 0) + 'px';
  var card = K.el('div', 'card', r), w = Math.min(o.width || 880, r.W - 80);
  card.style.width = w + 'px';
  card.style.left = (o.at === 'left' ? 40 : o.at === 'right' ? r.W - w - 40 : (r.W - w) / 2) + 'px';
  card.style.top = ((o.top || 0) / 2 + r.H / 2) + 'px';
  if (o.kicker) K.el('div', 'lab', card, o.kicker);
  if (o.title) K.el('div', 'ttl', card, o.title);
  gsap.set(card, {yPercent:-50, y:34});
  tl.to(scrim, {opacity:1, duration:.4}, tIn);
  tl.to(card, {opacity:1, y:0, duration:.45, ease:'power2.out'}, tIn + 0.1);
  var off = o.until === undefined ? null : K.clock(t0, t1, 1)(o.until), last = tIn, dots = [];
  lines.forEach(function(L){
    var ln = K.el('div', 'ln', card), dot = K.el('i', '', ln); K.el('span', '', ln, L.text);
    var t = Math.max(when(L.on), tIn + 0.4);
    gsap.set(ln, {x:-14});
    tl.to(ln, {opacity:1, x:0, duration:.3}, t);
    dots.push({d:dot, t:t}); last = t;
  });
  dots.forEach(function(D, k){
    K.pulse(tl, D.d, {scale:1.6}, D.t + 0.4, (k + 1 < dots.length ? dots[k + 1].t : (off === null ? t1 : off)) - 0.1, 0.7);
  });
  if (off !== null) { tl.to(card, {opacity:0, duration:.3}, off); tl.to(scrim, {opacity:0, duration:.4}, off); }
};
