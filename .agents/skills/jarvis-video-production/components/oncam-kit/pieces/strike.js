/* strike-through: a rejected idea. A red line runs through the words, a red X lands, and (optionally) what
   replaces it appears underneath. Red is used nowhere else in the look.
   Kit.strike(tl, t0, t1, slot, {
     kicker: 'THE USUAL ADVICE', text: 'Write a better prompt', sub: 'one long instruction, rewritten forever',
     on: 'that is not it',                                   // when the line is struck
     replace: {text: 'Give it a folder it can walk', on: 'instead'}
   }) */
Kit.strike = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'strike'), when = K.clock(t0, t1, o.replace ? 2 : 1);
  var col = K.el('div', 'col', r); gsap.set(col, {yPercent:-50});
  if (o.kicker) K.el('div', 'lab', col, o.kicker);
  var old = K.el('div', 'old', col), tx = K.el('div', 'tx', old), sp = K.el('span', '', tx, o.text);
  if (o.sub) K.el('div', 'sb', old, o.sub);
  var x = K.el('div', 'x', old), t = when(o.on);
  gsap.set(old, {y:20}); gsap.set(x, {scale:2.2});
  tl.to(old, {opacity:1, y:0, duration:.4, ease:'power2.out'}, t0 + 0.25);
  tl.to(sp, {backgroundSize:'100% 100%', duration:.45, ease:'power2.inOut'}, t);
  tl.to(x, {opacity:1, scale:1, duration:.22, ease:'power3.in'}, t + 0.4);
  tl.to(tx, {color:'rgba(243,234,216,.5)', duration:.3}, t + 0.6);
  var endX = t1;
  if (o.replace) {
    var nw = K.el('div', 'new', col), g = K.el('div', 'glow', nw); K.el('div', 'ok', nw); K.el('div', 'tx', nw, o.replace.text);
    var tr = Math.max(when(o.replace.on), t + 0.9);
    gsap.set(nw, {y:24});
    tl.to(nw, {opacity:1, y:0, duration:.4, ease:'power2.out'}, tr);
    K.pulse(tl, g, {opacity:.7}, tr + 0.5, t1 - 0.1);
    endX = tr;
  }
  K.pulse(tl, x, {scale:1.12}, t + 0.8, endX - 0.1, 0.7);
};
