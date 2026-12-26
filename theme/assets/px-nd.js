/* px-nd.js: the Portfolio landscape in 3D (ND.stage, nd-stage.js). Load it with defer, after nd-stage.js.
   PX.landscape(el, onPick) -> { set(data), dispose() }
   data = { bets: [{id, kind: 'keep'|'core'|'bet'|'plat'|'deal', short, people, fresh, test: 0..1, build: 0..1, size: 0..1,
                    known: true|false|null, shipped, low}], bench, debt, rate: 0..1, sel, names }
   Every number comes from client_code/pfmodel.py: a pawn is one person (half-tone = moved this quarter), floors are work
   done, the outline is work left, the flag is the test's answer, and raised, darkened tiles are upkeep debt.
   el holds the still version (.nd-still) and gets one label button per plot (.pf-tag). */
(function () {
  'use strict';
  var PX = window.PX = window.PX || {};
  var SLOTS = { keep: [-3.7, 2.75], core: [0, 2.75], plat: [3.7, 2.75], b0: [-3.7, -1.95], b1: [0, -1.95], b2: [3.7, -1.95], deal: [7.5, 2.75] };   // the request sits outside the plan
  var FLOORS = 8, MAXP = 80, TX = 14, TZ = 12, TS = 0.86;
  function slotOf(b, i) { return b.kind === 'bet' ? SLOTS['b' + i] : SLOTS[b.kind]; }
  function rnd(i) { var x = Math.sin(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); }

  function panes(T) {        // window posts for the walls
    var c = document.createElement('canvas'), g; c.width = 128; c.height = 32; g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, 128, 32);
    g.fillStyle = '#5b5b5b'; for (var x = 0; x <= 128; x += 21) g.fillRect(x - 2, 0, 4, 32); return new T.CanvasTexture(c);
  }

  PX.landscape = function (el, onPick) {
    var data = null, scene = null, tags = {}, tagBox = document.createElement('div');
    tagBox.className = 'pf-tags'; el.appendChild(tagBox);
    function label(b) {
      var t = tags[b.id];
      if (!t) {
        t = tags[b.id] = document.createElement(onPick ? 'button' : 'span'); t.className = 'pf-tag';
        if (onPick) { t.type = 'button'; t.addEventListener('click', function () { onPick(b.id); }); }
        t.innerHTML = '<b></b><span></span>'; tagBox.appendChild(t);
      }
      t.firstChild.textContent = b.people; t.lastChild.textContent = b.short;
      t.className = 'pf-tag' + (b.low ? ' low' : '') + (data.sel === b.id ? ' on' : '') + (b.known === false ? ' no' : '') + (b.shipped ? ' done' : '');
      if (onPick) t.setAttribute('aria-label', b.short + ': ' + b.people + (b.people === 1 ? ' person' : ' people') + '. Show it in the plan.');
      return t;
    }
    function build(ctx) {
      var T = ctx.THREE, S = ctx.scene, cam = ctx.camera, C = {}, group = new T.Group(); S.add(group);
      function read() {
        var dark = ctx.color('--c-bg', '#fff').getHSL({}).l < 0.5;
        C.dark = dark;
        C.ink = new T.Color(dark ? '#ffffff' : '#161616'); C.red = new T.Color('#e30613');
        C.tile = new T.Color(dark ? '#2b2b2b' : '#dcdcd8'); C.tile2 = new T.Color(dark ? '#333333' : '#d2d2ce'); C.worn = new T.Color(dark ? '#5a2024' : '#cf938d');
        C.pad = new T.Color(dark ? '#474746' : '#ffffff'); C.floor = new T.Color(dark ? '#c9c9c6' : '#ffffff'); C.glass = new T.Color(dark ? '#17181a' : '#24262a'); C.lit = new T.Color(dark ? '#f4f4f2' : '#8d8d89');
        C.half = new T.Color(dark ? '#8c8c8c' : '#a3a3a0'); C.slab = new T.Color(dark ? '#1b1b1b' : '#c4c4c0');
      }
      read();
      var hemi = new T.HemisphereLight(0xffffff, C.dark ? 0x222222 : 0xb9b5b0, C.dark ? 1.0 : 1.55); S.add(hemi);
      var key = new T.DirectionalLight(0xfff3e4, C.dark ? 2.1 : 2.3); key.position.set(-7, 13, 7); key.castShadow = true;
      key.shadow.mapSize.set(ctx.small ? 1024 : 2048, ctx.small ? 1024 : 2048); key.shadow.radius = 5; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03;
      key.shadow.camera.left = -10; key.shadow.camera.right = 11; key.shadow.camera.top = 9; key.shadow.camera.bottom = -9; key.shadow.camera.far = 34; S.add(key);
      var rim = new T.DirectionalLight(0xbfd2ff, C.dark ? 0.9 : 0.45); rim.position.set(8, 6, -9); S.add(rim);
      ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
      ctx.renderer.toneMapping = T.ACESFilmicToneMapping; ctx.renderer.toneMappingExposure = C.dark ? 1.0 : 1.12;

      function rounded(w, d, h, r) {
        var s = new T.Shape(), x = -w / 2, y = -d / 2;
        s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + d - r); s.quadraticCurveTo(x + w, y + d, x + w - r, y + d);
        s.lineTo(x + r, y + d); s.quadraticCurveTo(x, y + d, x, y + d - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
        var g = new T.ExtrudeGeometry(s, { depth: h, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 2, curveSegments: 4 });
        g.rotateX(-Math.PI / 2); return g;
      }
      var std = function (c, r, m) { return new T.MeshStandardMaterial({ color: c, roughness: r == null ? 0.7 : r, metalness: m || 0 }); };
      var o = new T.Object3D(), white = new T.Color(1, 1, 1);

      // the board: a slab and its tiles
      var slab = new T.Mesh(rounded(TX * TS + 0.7, TZ * TS + 0.7, 0.5, 0.12), std(C.slab, 0.8)); slab.position.y = -0.66; slab.receiveShadow = true; group.add(slab);
      var tiles = new T.InstancedMesh(rounded(TS - 0.1, TS - 0.1, 0.1, 0.03), std(white, 0.82), TX * TZ); tiles.receiveShadow = tiles.castShadow = true; group.add(tiles);
      var order = []; for (var i = 0; i < TX * TZ; i++) order.push(i); order.sort(function (a, b) { return rnd(a) - rnd(b); });
      order = order.filter(function (i) {   // only the ground between the plots breaks up
        var x = (i % TX - (TX - 1) / 2) * TS, z = (Math.floor(i / TX) - (TZ - 1) / 2) * TS;
        return !Object.keys(SLOTS).some(function (k) { return Math.abs(SLOTS[k][0] - x) < 1.85 && Math.abs(SLOTS[k][1] - z) < 1.85; });
      });
      var worn = new Float32Array(TX * TZ), wornTo = new Float32Array(TX * TZ);

      // plots: one object per piece of work
      var floorG = rounded(1.7, 1.7, 0.2, 0.05), glassG = new T.BoxGeometry(1.68, 1, 1.68), postG = new T.CylinderGeometry(0.025, 0.025, 1.5, 8);
      var plots = {}, floors = new T.InstancedMesh(floorG, std(white, 0.55), 7 * FLOORS), glass = new T.InstancedMesh(glassG, new T.MeshStandardMaterial({ color: white, roughness: 0.3, metalness: 0.15, map: panes(T) }), 7 * FLOORS);
      floors.castShadow = floors.receiveShadow = glass.castShadow = true; floors.frustumCulled = glass.frustumCulled = false; group.add(floors, glass);
      var flagG = (function () { var g = new T.PlaneGeometry(0.75, 0.42, 10, 1); g.translate(0.375, 0, 0); return g; })();
      function plot(b, i) {
        var s = slotOf(b, i), g = new T.Group(); g.position.set(s[0], 0, s[1]); group.add(g);
        var P = { g: g, idx: Object.keys(plots).length, lv: 0, to: 0, flag: 0, flagTo: 0, lit: 0, litTo: 0, kind: b.kind, y: 0 };
        var pad = new T.Mesh(rounded(3.1, 3.1, 0.07, 0.06), std(C.pad, 0.75)); pad.receiveShadow = true; pad.userData.id = b.id; g.add(pad); P.pad = pad; ctx.pickables.push(pad);
        var ring = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(3.2, 0.12, 3.2)), new T.LineBasicMaterial({ color: C.red })); ring.position.y = 0.05; ring.visible = false; g.add(ring); P.ring = ring;
        if (b.kind === 'bet' || b.kind === 'plat') {
          P.ghost = new T.LineSegments(new T.EdgesGeometry(new T.BoxGeometry(1.7, 1, 1.7)), new T.LineBasicMaterial({ color: C.ink, transparent: true, opacity: C.dark ? 0.5 : 0.38 })); g.add(P.ghost);
        }
        if (b.kind === 'bet') {
          P.pole = new T.Mesh(postG, std(C.ink, 0.4, 0.4)); P.pole.castShadow = true; g.add(P.pole);
          P.cloth = new T.Mesh(flagG.clone(), new T.MeshStandardMaterial({ color: C.red, roughness: 0.75, side: T.DoubleSide })); P.cloth.castShadow = true; g.add(P.cloth);
        }
        if (b.kind === 'keep') machinery(g, P);
        if (b.kind === 'deal') crate(g, P);
        plots[b.id] = P; return P;
      }
      o.position.set(0, 0, 0); o.scale.setScalar(0.0001); o.updateMatrix(); for (i = 0; i < 7 * FLOORS; i++) { floors.setMatrixAt(i, o.matrix); glass.setMatrixAt(i, o.matrix); }
      function machinery(g, P) {   // the plant that keeps everything running: two tanks, pipes and a slow wheel
        var m = std(C.floor, 0.45, 0.15), dk = std(C.glass, 0.4, 0.4), rd = std(C.red, 0.5);
        [[-0.5, 0.62, -0.35, 0.42, 1.1], [0.32, 0.47, -0.5, 0.32, 0.8]].forEach(function (a) {
          var c = new T.Mesh(new T.CylinderGeometry(a[3], a[3], a[4], 28), m), top = new T.Mesh(new T.SphereGeometry(a[3], 28, 12, 0, 6.283, 0, 1.571), m); top.scale.y = 0.45;
          c.position.set(a[0], a[1], a[2]); top.position.set(a[0], a[1] + a[4] / 2, a[2]); c.castShadow = top.castShadow = c.receiveShadow = true; g.add(c, top);
          var band = new T.Mesh(new T.TorusGeometry(a[3] + 0.012, 0.022, 8, 32), dk); band.rotation.x = Math.PI / 2; band.position.set(a[0], a[1] + 0.12, a[2]); g.add(band);
        });
        var path = new T.CatmullRomCurve3([new T.Vector3(-0.5, 0.3, 0), new T.Vector3(-0.4, 0.3, 0.35), new T.Vector3(0.35, 0.3, 0.38), new T.Vector3(0.6, 0.3, 0), new T.Vector3(0.45, 0.42, -0.4)]);
        var pipe = new T.Mesh(new T.TubeGeometry(path, 36, 0.06, 10), dk); pipe.castShadow = true; g.add(pipe);
        var w = P.wheel = new T.Group(), rimM = new T.Mesh(new T.TorusGeometry(0.24, 0.035, 10, 32), rd); w.add(rimM);
        for (var k = 0; k < 3; k++) { var sp = new T.Mesh(new T.CylinderGeometry(0.018, 0.018, 0.46, 6), rd); sp.rotation.z = k * Math.PI / 3; w.add(sp); }
        w.position.set(0, 0.42, 0.5); w.children.forEach(function (c) { c.castShadow = true; }); g.add(w);
      }
      function crate(g, P) {       // the request: a crate with a red strap
        var bx = new T.Mesh(rounded(1.1, 1.1, 0.8, 0.05), std(C.floor, 0.7)), st = new T.Mesh(new T.BoxGeometry(0.2, 0.92, 1.19), std(C.red, 0.6)); bx.position.y = 0.1; st.position.y = 0.53;
        bx.castShadow = st.castShadow = bx.receiveShadow = true; g.add(bx, st); P.crate = [bx, st];
      }

      // people: a pawn each
      var bodyG = new T.LatheGeometry([[0, 0], [0.125, 0], [0.13, 0.03], [0.1, 0.07], [0.075, 0.2], [0.06, 0.27], [0.085, 0.29], [0.05, 0.31], [0, 0.31]].map(function (p) { return new T.Vector2(p[0], p[1]); }), 14), headG = new T.SphereGeometry(0.088, 14, 12); headG.translate(0, 0.375, 0);
      var pm = std(white, 0.42), bodies = new T.InstancedMesh(bodyG, pm, MAXP), heads = new T.InstancedMesh(headG, pm, MAXP); bodies.castShadow = heads.castShadow = true; bodies.frustumCulled = heads.frustumCulled = false; group.add(bodies, heads);
      var people = [], halo = new T.Color();
      for (i = 0; i < MAXP; i++) people.push({ at: null, x: 0, z: 0, tx: 0, tz: 0, on: false, s: 0, half: 0, seed: rnd(i + 3), c: new T.Color() });

      function spot(id, n) {       // places around the building, front and sides first
        var P = plots[id], ring = [];
        if (id === 'bench') return [-5.52 - (n % 2) * 0.36, -3.4 + Math.floor(n / 2) * 0.42];
        for (var a = 0; a < 8; a++) ring.push([-1.26 + a * 0.36, 1.27]);
        for (a = 0; a < 6; a++) ring.push([1.27, 0.9 - a * 0.36]);
        for (a = 0; a < 6; a++) ring.push([-1.27, 0.9 - a * 0.36]);
        for (a = 0; a < 6; a++) ring.push([-0.9 + a * 0.36, -1.27]);
        for (a = 0; a < 40; a++) ring.push([-1.26 + (a % 8) * 0.36, 1.62 + Math.floor(a / 8) * 0.34]);
        var r = ring[Math.min(n, ring.length - 1)]; return [P.g.position.x + r[0], P.g.position.z + r[1]];
      }
      function seat(d, jump) {     // move as few pawns as possible
        var want = {}, have = {}, free = [];
        d.bets.forEach(function (b) { want[b.id] = Math.min(b.people, 34); }); want.bench = Math.min(24, d.bench || 0);
        people.forEach(function (p) { if (!p.on) return; if (p.at && want[p.at] !== undefined && (have[p.at] || 0) < want[p.at]) { have[p.at] = (have[p.at] || 0) + 1; } else { free.push(p); p.at = null; } });
        Object.keys(want).forEach(function (id) {
          for (var k = have[id] || 0; k < want[id]; k++) {
            var p = free.shift();
            if (!p) { p = people.find(function (q) { return !q.on; }); if (!p) return; p.on = true; p.x = -6.4; p.z = 4.4 + p.seed; p.s = 0; }
            p.at = id;
          }
        });
        free.forEach(function (p) { p.on = false; p.at = null; });
        var n = {}, fresh = {}; d.bets.forEach(function (b) { fresh[b.id] = b.people - (b.fresh || 0); });
        people.forEach(function (p) {
          if (!p.on) return; var k = n[p.at] = (n[p.at] || 0) + 1, s = spot(p.at, k - 1); p.tx = s[0]; p.tz = s[1];
          p.half = p.at === 'bench' || k > fresh[p.at] ? 1 : 0;
          if (jump) { p.x = p.tx; p.z = p.tz; p.s = 1; }
        });
      }
      function apply(d, jump) {
        var bi = 0, seen = {};
        d.bets.forEach(function (b) {
          var P = plots[b.id] || plot(b, bi); if (b.kind === 'bet') bi++; seen[b.id] = 1; P.g.visible = true;
          P.size = b.size || 1; P.H = b.kind === 'bet' ? 0.7 + 2.3 * P.size : 1.7;       // the outline's height = the work this bet needs
          P.to = b.kind === 'core' ? 0.35 + 0.65 * (d.rate || 0) : b.kind === 'keep' || b.kind === 'deal' ? 0 : b.kind === 'plat' ? b.build : 0.14 * b.test + 0.86 * b.build;
          P.flagTo = b.known === true || b.known === false ? 1 : 0; P.known = b.known; P.litTo = b.shipped || b.kind === 'core' ? 1 : 0;
          P.ring.visible = d.sel === b.id; P.shipped = b.shipped; P.stop = b.known === false && !b.people && !b.shipped;
          if (jump) { P.lv = P.to; P.flag = P.flagTo; P.lit = P.litTo; }
        });
        Object.keys(plots).forEach(function (id) { if (!seen[id]) plots[id].g.visible = false; });
        var n = Math.min(order.length, Math.round((d.debt || 0) * 3.4)), c = 0; wornTo.fill(0);
        for (var i = 0; i < order.length && c < n; i++) { wornTo[order[i]] = 0.55 + rnd(order[i] + 9) * 0.45; c++; }
        if (jump) worn.set(wornTo);
        seat(d, jump); if (el.clientWidth) resize(el.clientWidth, Math.max(1, el.clientHeight));
      }
      var fc = new T.Color(), dirtyTiles = true;
      function drawTiles() {
        for (var i = 0; i < TX * TZ; i++) {
          var x = (i % TX - (TX - 1) / 2) * TS, z = (Math.floor(i / TX) - (TZ - 1) / 2) * TS, w = worn[i];
          o.position.set(x, -0.12 + w * 0.06, z); o.rotation.set((rnd(i + 1) - 0.5) * 0.42 * w, 0, (rnd(i + 2) - 0.5) * 0.42 * w); o.scale.setScalar(1); o.updateMatrix(); tiles.setMatrixAt(i, o.matrix);
          fc.copy((i % TX + Math.floor(i / TX)) % 2 ? C.tile : C.tile2).lerp(C.worn, w * 0.85); tiles.setColorAt(i, fc);
        }
        tiles.instanceMatrix.needsUpdate = true; tiles.instanceColor.needsUpdate = true;
      }
      function drawPlots(t) {
        var k = 0; o.rotation.set(0, 0, 0);
        Object.keys(plots).forEach(function (id) {
          var P = plots[id], tall = P.kind === 'bet' || P.kind === 'plat' || P.kind === 'core', H = P.H, fh = H / FLOORS;
          for (var f = 0; f < FLOORS; f++, k++) {
            var fill = tall && P.g.visible ? Math.max(0, Math.min(1, P.lv * FLOORS - f)) : 0;
            o.position.set(P.g.position.x, 0.1 + f * fh, P.g.position.z); o.scale.set(fill ? 1 : 0.0001, fill ? fh * 1.25 : 0.0001, fill ? 1 : 0.0001); o.updateMatrix(); floors.setMatrixAt(k, o.matrix);
            fc.copy(P.stop ? C.half : C.floor); if (P.shipped && f === FLOORS - 1) fc.copy(P.known === false ? C.half : C.red); floors.setColorAt(k, fc);
            var wall = f < FLOORS - 1 && fill >= 0.999 ? Math.max(0, Math.min(1, P.lv * FLOORS - f - 1)) * fh * 0.7 : 0;   // the wall rises with the floor above it
            o.position.y += fh * 0.32 + wall / 2; o.scale.set(wall ? 1 : 0.0001, Math.max(0.0001, wall), wall ? 1 : 0.0001); o.updateMatrix(); glass.setMatrixAt(k, o.matrix);
            fc.copy(C.glass).lerp(C.lit, P.known === false ? 0 : P.lit * (rnd(k + 5) > 0.35 ? 0.85 : 0.2)); glass.setColorAt(k, fc);
          }
          if (P.ghost) { P.ghost.scale.y = H; P.ghost.position.y = 0.09 + H / 2; P.ghost.visible = !P.shipped; }
          if (P.pole) {
            var top = 0.09 + H * P.lv; P.pole.visible = P.cloth.visible = P.flag > 0.02;
            P.pole.position.set(-0.68, top + 0.75 * P.flag, 0.68); P.pole.scale.y = Math.max(0.01, P.flag);
            P.cloth.position.set(-0.66, top + (P.known === false ? 0.62 : 1.26) * P.flag, 0.68); P.cloth.material.color.copy(P.known === false ? C.half : C.red);
            P.cloth.rotation.z = P.known === false ? -0.5 : 0;
            var a = P.cloth.geometry.attributes.position; for (var v = 0; v < a.count; v++) a.setZ(v, Math.sin(a.getX(v) * 7 - (ctx.still ? 0 : t * 2.4)) * 0.05 * a.getX(v) * 1.6); a.needsUpdate = true;
          }
        });
        floors.instanceMatrix.needsUpdate = glass.instanceMatrix.needsUpdate = true; floors.instanceColor.needsUpdate = glass.instanceColor.needsUpdate = true;
      }
      function drawPeople(t, moving) {
        for (var i = 0; i < MAXP; i++) {
          var p = people[i], dx = p.tx - p.x, dz = p.tz - p.z, far = Math.hypot(dx, dz), hop = moving && far > 0.05 ? Math.abs(Math.sin(t * 11 + p.seed * 6)) * 0.07 : 0;
          o.position.set(p.x, (p.at === 'bench' || far > 0.4 ? 0 : 0.1) + hop, p.z); o.rotation.set(0, 0, hop ? Math.sin(t * 11 + p.seed * 6) * 0.12 : 0); o.scale.setScalar(Math.max(0.0001, p.s) * 1.12); o.updateMatrix();
          bodies.setMatrixAt(i, o.matrix); heads.setMatrixAt(i, o.matrix); fc.copy(p.half ? C.half : C.ink); bodies.setColorAt(i, fc); halo.copy(fc); heads.setColorAt(i, halo);
        }
        bodies.instanceMatrix.needsUpdate = heads.instanceMatrix.needsUpdate = true; bodies.instanceColor.needsUpdate = heads.instanceColor.needsUpdate = true;
      }
      var v3 = new T.Vector3();
      function place() {           // the labels sit in front of each plot
        if (!data) return; var W = el.clientWidth, Hh = el.clientHeight, bi = 0, seen = {};
        data.bets.forEach(function (b) {
          var s = slotOf(b, bi); if (b.kind === 'bet') bi++; var t = label(b); seen[b.id] = 1;
          v3.set(s[0], 0, s[1] + 2.05).project(cam); t.hidden = false;
          t.style.transform = 'translate(-50%,-50%) translate(' + Math.round((v3.x + 1) / 2 * W) + 'px,' + Math.round((1 - v3.y) / 2 * Hh) + 'px)';
        });
        Object.keys(tags).forEach(function (id) { if (!seen[id]) tags[id].hidden = true; });
      }
      function resize(w, h) {      // the whole board fits, at any shape
        var hf = Math.atan(Math.tan(cam.fov * Math.PI / 360) * (w / h)), deal = data && data.bets.some(function (b) { return b.kind === 'deal'; }), wide = deal ? 8.6 : 6.9, dist = Math.max(wide / Math.tan(hf) + 3.4, 4.9 / Math.tan(cam.fov * Math.PI / 360));
        var tilt = 0.8, cx = deal ? 1.5 : 0; cam.position.set(cx, Math.sin(tilt) * dist, Math.cos(tilt) * dist + 0.4); cam.lookAt(cx, 0.35, 0.35); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); place();
      }
      function ease(a, b, s) { return Math.abs(b - a) < 0.0015 ? b : a + (b - a) * s; }
      scene = { apply: function (d) { apply(d, ctx.still); }, first: true };
      if (data) apply(data, true);
      drawTiles();
      var seenTheme = document.documentElement.getAttribute('data-theme');
      return {
        resize: resize,
        frame: function (t, dt) {
          var s = 1 - Math.pow(0.004, dt), live = !ctx.still;
          if (live) {
            Object.keys(plots).forEach(function (id) { var P = plots[id]; P.lv = ease(P.lv, P.to, s * 0.55); P.flag = ease(P.flag, P.flagTo, s); P.lit = ease(P.lit, P.litTo, s * 0.4); if (P.wheel) P.wheel.rotation.z -= dt * 0.7; });
            for (var i = 0; i < MAXP; i++) {
              var p = people[i], dx = p.tx - p.x, dz = p.tz - p.z, d = Math.hypot(dx, dz), step = Math.min(d, dt * (2.2 + d * 1.3));
              if (d > 0.001 && p.on) { p.x += dx / d * step; p.z += dz / d * step; } p.s = ease(p.s, p.on ? 1 : 0, s);
            }
          } else for (var j = 0; j < MAXP; j++) people[j].s = people[j].on ? 1 : 0;
          var ch = dirtyTiles; for (var q = 0; q < worn.length; q++) if (worn[q] !== wornTo[q]) { worn[q] = live ? ease(worn[q], wornTo[q], s * 0.5) : wornTo[q]; ch = true; }
          if (ch) { drawTiles(); dirtyTiles = false; }
          drawPlots(t); drawPeople(t, live);
        },
        pick: function (obj) { if (onPick && obj.userData.id) onPick(obj.userData.id); }
      };
    }
    var h = null;
    function mount() { scene = null; h = window.ND && window.ND.stage(el, { fov: 30, camera: [0, 14, 15], look: [0, 0.5, 0.5], build: build }); }
    mount();
    var mo = new MutationObserver(function () { if (h) { h.dispose(); el.classList.remove('nd-on'); mount(); } });
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    return {
      set: function (d) { data = d; if (scene) { scene.apply(d); if (h) h.redraw(); } },
      dispose: function () { mo.disconnect(); if (h) h.dispose(); tagBox.remove(); tags = {}; }
    };
  };
})();
