/* oncam-frame: mounts the frame of one chapter on the registered timeline `tl`.
   All motion goes on tl (a bare gsap.to renders frozen). Times are seconds into THIS chapter.
   F (written by scene.py) = {
     chapters:[{id,title}], now: index of this chapter, dur,
     cues:[{id,layout,start,end,desc}],          // start/end relative to the chapter
     caps:[{s,e,words:[{w,t}]}]                  // caption groups, relative times
   } */
(function(){
  var BOX = {                                     // where the footage sits in each layout
    CAM:    {left:0,    top:0,   width:1920, height:1080, borderRadius:0,  opacity:1},
    CORNER: {left:1352, top:612, width:512,  height:288,  borderRadius:18, opacity:1},
    SPLIT:  {left:0,    top:0,   width:760,  height:1080, borderRadius:0,  opacity:1},
    VISUAL: {left:1352, top:612, width:512,  height:288,  borderRadius:18, opacity:0}
  };
  var AREA = {                                    // where a cue's graphic sits
    CAM:    {left:80,  top:130, width:1760, height:780},
    CORNER: {left:80,  top:130, width:1220, height:770},
    SPLIT:  {left:820, top:130, width:1020, height:780},
    VISUAL: {left:80,  top:130, width:1760, height:780}
  };
  var T = 0.5;                                    // layout move time
  var CARD = 2.05;                                // the chapter card covers the frame until here: nothing appears under it

  function el(tag, cls, parent, text){
    var e = document.createElement(tag); if (cls) e.className = cls;
    if (text != null) e.textContent = text; if (parent) parent.appendChild(e); return e;
  }

  window.mountFrame = function(tl, F){
    var root = document.getElementById('root');

    // background drift: the frame is never frozen
    tl.fromTo('#bg .dots', {x:0, y:0}, {x:-40, y:-40, duration:F.dur, ease:'none'}, 0);

    // ---- camera box: one tween per layout change, nothing overlapping
    var first = F.cues.length ? F.cues[0].layout : 'CAM';
    tl.set('#cam', BOX[first], 0);
    var lab = document.getElementById('cam-label');
    function labelAt(b){ return {left: b.left + 4, top: b.top + b.height + 16}; }
    tl.set('#cam-label', Object.assign({opacity:0}, labelAt(BOX.CORNER)), 0);
    if (first === 'CORNER') tl.to('#cam-label', {opacity:1, duration:.25}, CARD);
    var prev = first;
    F.cues.forEach(function(c){
      if (c.layout === prev) return;
      var t = Math.max(0, c.start - 0.1);
      tl.to('#cam', Object.assign({duration:T, ease:'power2.inOut'}, BOX[c.layout]), t);
      tl.to('#cam-label', {opacity: c.layout === 'CORNER' ? 1 : 0, duration:.25}, Math.max(CARD, t + (c.layout === 'CORNER' ? T : 0)));
      prev = c.layout;
    });

    // ---- progress rail: hidden on CAM shots
    var rail = document.getElementById('rail');
    F.chapters.forEach(function(ch, i){
      el('div', 'dot' + (i < F.now ? ' done' : i === F.now ? ' now' : ''), rail);
    });
    el('div', 'name', rail, F.chapters[F.now].title);
    var railOn = null;
    F.cues.forEach(function(c){
      var on = c.layout !== 'CAM';
      if (on === railOn) return;
      tl.to('#rail', {opacity: on ? 1 : 0, duration:.3}, Math.max(CARD, c.start));
      railOn = on;
    });

    // ---- graphic slots: a cue's own graphic (graphics/<id>.html) or a ghost describing it
    F.cues.forEach(function(c){
      var s = document.getElementById('slot-' + c.id.replace(/\./g, '-'));
      if (!s) return;
      var a = AREA[c.layout];
      s.style.left = a.left + 'px'; s.style.top = a.top + 'px';
      s.style.width = a.width + 'px'; s.style.height = a.height + 'px';
      var s0 = Math.max(c.start, CARD - 0.15);      // a chapter's first cue waits for the chapter card to leave
      tl.fromTo(s, {opacity:0, y:18}, {opacity:1, y:0, duration:.35, ease:'power2.out'}, s0 + 0.15);
      tl.to(s, {opacity:0, duration:.25}, Math.max(s0 + 0.6, c.end - 0.25));
      var fn = window['cue_' + c.id.replace(/\./g, '_')];
      if (fn) fn(tl, s0, c.end, s);
    });

    // ---- chapter card: wipes in over the first moments of the chapter
    var card = document.getElementById('card');
    card.querySelector('.num').textContent = String(F.now + 1).padStart(2, '0');
    card.querySelector('.title').textContent = F.chapters[F.now].title;
    tl.fromTo('#card', {xPercent:-100, autoAlpha:1}, {xPercent:0, duration:.45, ease:'power3.out'}, 0);
    tl.fromTo('#card .num', {y:40, opacity:0}, {y:0, opacity:1, duration:.4}, .25);
    tl.fromTo('#card .title', {y:40, opacity:0}, {y:0, opacity:1, duration:.4}, .35);
    tl.to('#card', {xPercent:100, duration:.45, ease:'power3.in'}, 1.6);
    tl.set('#card', {autoAlpha:0}, 2.1);

    // ---- captions: 2 to 4 words at a time, the spoken word in gold
    var caps = document.getElementById('caps');
    F.caps.forEach(function(g, gi){
      var box = el('div', 'cap', caps); box.id = 'cap-' + gi;
      var spans = g.words.map(function(w, wi){
        var sp = el('span', 'w', box, w.w); sp.id = 'cap-' + gi + '-' + wi;
        if (wi < g.words.length - 1) box.appendChild(document.createTextNode(' '));
        return sp;
      });
      tl.set(box, {opacity:1}, g.s);
      tl.set(box, {opacity:0}, g.e);
      g.words.forEach(function(w, wi){
        tl.set(spans[wi], {color:'#e0a43a'}, w.t);
        if (wi < g.words.length - 1) tl.set(spans[wi], {color:'#ffffff'}, g.words[wi + 1].t);
      });
    });
  };
})();
