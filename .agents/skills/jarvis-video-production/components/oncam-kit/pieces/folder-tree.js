/* folder tree: a workspace; rows light up as they are named, and stay bright once seen.
   Kit.folderTree(tl, t0, t1, slot, {
     title: 'research-workspace/',
     items: [{name:'AGENTS.md', depth:1, kind:'file'|'folder', on:'the door', note:'the door'}, ...]
   })
   A row with no `on` is context: it stays dim. `note` is a pill that lands beside the row when it lights.
   Up to about 11 rows fit a slot. */
Kit.folderTree = function(tl, t0, t1, slot, o){
  var K = Kit, r = K.root(slot, 'tree'), n = o.items.length, top = o.title ? 76 : 0;
  if (o.title) K.el('div', 'head lab', r, o.title);
  var rh = Math.min(84, (r.H - top) / n), fs = rh >= 80 ? 40 : rh >= 72 ? 36 : 32;   // fewer rows, bigger type
  var named = o.items.filter(function(it){ return it.on !== undefined; });
  var when = K.clock(t0, t1, named.length), lit = [];
  o.items.forEach(function(it, i){
    var row = K.el('div', 'row', r);
    row.style.top = (top + i * rh) + 'px'; row.style.height = rh + 'px';
    var bg = K.el('div', 'bg', row);
    for (var d = 0; d < (it.depth || 0); d++) K.el('div', 'ind', row);
    var ico = K.el('div', 'ico ' + (it.kind === 'file' ? 'file' : 'folder'), row);
    var nm = K.el('div', 'nm', row, it.name); nm.style.fontSize = fs + 'px';
    var note = it.note ? K.el('div', 'note', row, it.note) : null;
    tl.to(row, {opacity:.5, duration:.3}, t0 + 0.25 + i * 0.05);
    if (it.on !== undefined) lit.push({row:row, bg:bg, ico:ico, nm:nm, note:note, t:when(it.on)});
  });
  lit.forEach(function(L, k){
    var nxt = k + 1 < lit.length ? lit[k + 1].t : t1;
    tl.to(L.row, {opacity:1, duration:.25}, L.t);
    tl.to(L.bg, {opacity:1, duration:.25}, L.t);
    tl.to(L.ico, {color:K.tone.gold, duration:.25}, L.t);
    tl.to(L.nm, {color:'#ffffff', duration:.25}, L.t);
    if (L.note) { gsap.set(L.note, {scale:.6, transformOrigin:'0 50%'});
      tl.to(L.note, {opacity:1, scale:1, duration:.35, ease:'back.out(2)'}, L.t + 0.15); }
    K.pulse(tl, L.bg, {opacity:.45}, L.t + 0.5, nxt - 0.1);
    if (k + 1 < lit.length) {
      tl.to(L.bg, {opacity:0, duration:.3}, nxt);
      tl.to(L.ico, {color:K.tone.teal, duration:.3}, nxt);
    }
  });
};
