/* oncam-kit core: helpers every piece uses. Loaded before pieces/*.js.
   A piece is called from a cue's graphic file:
     window.cue_2_3 = function(tl, t0, t1, slot){ Kit.folderTree(tl, t0, t1, slot, {...}); };
   t0/t1 are the cue's start/end in the chapter. All motion goes on tl (a bare gsap.to renders frozen).

   WHEN an item appears ("on"):
     on: "the door"   on the first of those spoken words (searched in the cue's words after the item before it,
                      then anywhere in the cue)
     on: 2.4          2.4 s after the cue starts
     (left out)       spread evenly across the cue
   A phrase that is not found is reported with console.error and falls back to the even spread. */
(function(){
  var K = window.Kit = {};
  K.tone = {gold:'#e0a43a', teal:'#3fa7a0', cream:'#f3ead8', red:'#d4483b', navy:'#0f1a2b'};

  K.el = function(tag, cls, parent, text){
    var e = document.createElement(tag); if (cls) e.className = cls;
    if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e;
  };

  // the piece's own layer inside the slot; several pieces may share one slot (screen + card, tree + chips)
  K.root = function(slot, name){
    var r = K.el('div', 'kit kit-' + name, slot);
    r.W = parseFloat(slot.style.width) || slot.clientWidth || 1760;
    r.H = parseFloat(slot.style.height) || slot.clientHeight || 780;
    return r;
  };

  function norm(s){ return String(s).toLowerCase().replace(/[^a-z0-9 ]/g, '').trim(); }
  K.words = function(){
    if (K._w) return K._w;
    var out = [], F = window.KIT_F;
    if (F && F.caps) F.caps.forEach(function(g){ g.words.forEach(function(w){
      norm(w.w).split(' ').forEach(function(p){ if (p) out.push({w:p, t:w.t}); }); }); });
    return (K._w = out);
  };

  // clock(t0, t1, n) -> when(on): the chapter time for the next of n items
  K.clock = function(t0, t1, n){
    var after = t0, i = 0, W = K.words();
    return function(on){
      var even = t0 + 0.6 + i * Math.max(0.5, (t1 - t0 - 1.6) / Math.max(1, n)), t = even;
      if (typeof on === 'number') t = t0 + on;
      else if (typeof on === 'string') {
        var q = norm(on).split(' '), hit = null;
        [after, t0].forEach(function(from){           // in order first; then anywhere in the cue
          for (var a = 0; a + q.length <= W.length && hit === null; a++) {
            if (W[a].t < from - 0.01 || W[a].t > t1) continue;
            var ok = true;
            for (var b = 0; b < q.length; b++) if (W[a + b].w !== q[b]) { ok = false; break; }
            if (ok) hit = W[a].t;
          }
        });
        if (hit === null) console.error('[kit] spoken words not found after ' + after.toFixed(1) + ' s: "' + on + '"');
        else t = hit;
      }
      i++;
      t = Math.min(Math.max(t, t0), Math.max(t0, t1 - 0.4));
      after = t;
      return t;
    };
  };

  // a small loop between two times, so a held graphic stays alive (look.md: anything held over 5 s)
  K.pulse = function(tl, target, vars, from, to, period){
    period = period || 0.9;
    var n = Math.floor((to - from) / period);
    if (n < 2) return;
    if (n % 2) n--;                                  // even count of half-cycles: ends where it began
    tl.to(target, Object.assign({duration:period, ease:'sine.inOut', yoyo:true, repeat:n - 1}, vars), from);
  };
})();
