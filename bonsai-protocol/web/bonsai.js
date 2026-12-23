"use strict";
/* Rendering + controls for the Bonsai Protocol in-browser simulation.
   The simulation itself (simulate, makeTrace) lives in index.html. */

(function () {
  var reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var state = { policy: "bonsai", scenario: "steady_pressure", seed: 42, tick: 0, playing: false };
  var current = null;          /* latest simulate() result for state.policy */
  var tickChangedAt = 0;       /* for falling-cut animation */
  var lastAdvance = 0;

  var canvas = document.getElementById("tree");
  var ctx = canvas.getContext("2d");
  var W = 960, H = 640;
  var dpr = Math.min(2, window.devicePixelRatio || 1);
  canvas.width = W * dpr; canvas.height = H * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  var spark = document.getElementById("spark");
  var sctx = spark.getContext("2d");

  function $(id) { return document.getElementById(id); }
  function fmt(n) { return Math.round(n).toLocaleString("en-GB"); }
  function healthWord(h) {
    return h >= 0.8 ? "thriving" : h >= 0.6 ? "healthy" : h >= 0.42 ? "stressed" : h >= 0.25 ? "sickly" : "critical";
  }

  /* ---------- geometry: stable per branch id ---------- */
  function branchGeom(br, sim, trunkTop, baseX, baseY) {
    var h1 = hash01(br.id * 7 + 1), h2 = hash01(br.id * 13 + 5), h3 = hash01(br.id * 29 + 9);
    var attachFrac = 0.18 + 0.78 * h1;                 /* height up the trunk */
    var attachY = baseY - (baseY - trunkTop) * attachFrac;
    var lean = Math.sin(attachFrac * 2.4) * 26;        /* trunk curve */
    var attachX = baseX + lean * attachFrac;
    var side = h2 < 0.5 ? -1 : 1;
    if (attachFrac > 0.88) side = h2 < 0.5 ? -0.35 : 0.35; /* apex stays near centre */
    var len, angle;
    if (sim.policy === "bonsai") {
      /* Wired into tiers: near-horizontal, length capped by the pot. */
      len = Math.min(168, 58 + Math.sqrt(br.size) * 34) * (1.12 - attachFrac * 0.42);
      angle = side * (0.82 + h3 * 0.22);               /* from vertical */
    } else {
      /* Wild: long, any angle, drooping under its own weight. */
      len = Math.min(345, 85 + Math.sqrt(br.size) * 62);
      angle = side * (0.30 + h3 * 1.18);
    }
    var endX = attachX + Math.sin(angle) * len;
    var endY = attachY - Math.cos(angle) * len + (sim.policy === "bonsai" ? -6 : len * 0.10);
    var midX = attachX + Math.sin(angle) * len * 0.55;
    var midY = attachY - Math.cos(angle) * len * 0.62 - (sim.policy === "bonsai" ? 10 : 2);
    return { ax: attachX, ay: attachY, mx: midX, my: midY, ex: endX, ey: endY, side: side, frac: attachFrac };
  }

  function foliage(sim, x, y, scale, seedN) {
    var rest = sim.season === "rest";
    var sick = sim.health < 0.45;
    var greens = rest
      ? ["#7d8f4a", "#93a354", "#a8a95c", "#6d7f42"]
      : sick
        ? ["#6b7a3e", "#7d8a48", "#8a7a3e", "#5c6b36"]
        : ["#2e6b3e", "#3a7d4a", "#458a52", "#265c34"];
    var flat = sim.policy === "bonsai";
    for (var i = 0; i < 7; i++) {
      var a = hash01(seedN * 17 + i * 3), b = hash01(seedN * 23 + i * 7);
      var rx = (flat ? 46 : 34) * scale * (0.62 + a * 0.55);
      var ry = (flat ? 13.5 : 24) * scale * (0.62 + b * 0.55);
      var ox = (a - 0.5) * (flat ? 58 : 40) * scale;
      var oy = (b - 0.5) * (flat ? 12 : 30) * scale - i * 1.6;
      ctx.fillStyle = greens[i % greens.length];
      ctx.globalAlpha = 0.88;
      ctx.beginPath(); ctx.ellipse(x + ox, y + oy, rx, ry, (a - 0.5) * 0.35, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
    if (!rest && sim.policy === "bonsai") { /* fresh buds in growth season */
      ctx.fillStyle = "#9cc46a";
      for (var j = 0; j < 5; j++) {
        var c = hash01(seedN * 31 + j * 11);
        ctx.beginPath();
        ctx.ellipse(x + (c - 0.5) * 74 * scale, y - 9 * scale - c * 6, 4.5 * scale, 3 * scale, 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  function drawBranch(sim, br, geom, alpha, dy, rot) {
    ctx.save();
    ctx.globalAlpha = alpha;
    if (dy || rot) { ctx.translate(geom.ax, geom.ay + dy); ctx.rotate(rot); ctx.translate(-geom.ax, -geom.ay); }
    var wdt = Math.max(2.2, Math.min(11, Math.sqrt(br.size) * 2.5));
    ctx.strokeStyle = "#5d4128"; ctx.lineCap = "round";
    ctx.lineWidth = wdt;
    ctx.beginPath(); ctx.moveTo(geom.ax, geom.ay);
    ctx.quadraticCurveTo(geom.mx, geom.my, geom.ex, geom.ey); ctx.stroke();
    ctx.strokeStyle = "#77563a"; ctx.lineWidth = Math.max(1.2, wdt * 0.45);
    ctx.beginPath(); ctx.moveTo(geom.ax, geom.ay - wdt * 0.22);
    ctx.quadraticCurveTo(geom.mx, geom.my - wdt * 0.22, geom.ex, geom.ey); ctx.stroke();
    /* twiglets */
    ctx.strokeStyle = "#5d4128"; ctx.lineWidth = 1.6;
    for (var i = 0; i < 3; i++) {
      var t = 0.55 + i * 0.18;
      var px = geom.ax + (geom.ex - geom.ax) * t, py = geom.ay + (geom.ey - geom.ay) * t;
      ctx.beginPath(); ctx.moveTo(px, py);
      ctx.lineTo(px + geom.side * (16 + i * 5), py - 13 + i * 4); ctx.stroke();
    }
    if (sim.policy === "bonsai") { /* copper wiring ticks along the branch */
      ctx.strokeStyle = "rgba(176,112,58,0.75)"; ctx.lineWidth = 1.7;
      for (var k = 1; k <= 5; k++) {
        var tt = k / 6;
        var qx = geom.ax + (geom.ex - geom.ax) * tt, qy = geom.ay + (geom.ey - geom.ay) * tt;
        ctx.beginPath(); ctx.moveTo(qx - 4, qy + 5); ctx.lineTo(qx + 4, qy - 5); ctx.stroke();
      }
    }
    foliage(sim, geom.ex, geom.ey, Math.max(0.5, Math.min(sim.policy === "bonsai" ? 1.5 : 1.05, Math.sqrt(br.size) / 2.6)), br.id + 3);
    ctx.restore();
  }

  function draw(sim, now) {
    var rest = sim.season === "rest";
    /* sky */
    var sky = ctx.createLinearGradient(0, 0, 0, H);
    if (rest) { sky.addColorStop(0, "#c3cdd2"); sky.addColorStop(0.65, "#e3ddc8"); sky.addColorStop(1, "#ece2c9"); }
    else { sky.addColorStop(0, "#dcecc9"); sky.addColorStop(0.6, "#f2eccf"); sky.addColorStop(1, "#f6eeda"); }
    ctx.fillStyle = sky; ctx.fillRect(0, 0, W, H);
    /* sun / pale rest-season disc */
    ctx.fillStyle = rest ? "rgba(240,238,228,0.95)" : "rgba(250,214,120,0.95)";
    ctx.beginPath(); ctx.arc(828, 92, rest ? 34 : 42, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = rest ? "rgba(240,238,228,0.35)" : "rgba(250,214,120,0.30)";
    ctx.beginPath(); ctx.arc(828, 92, 66, 0, Math.PI * 2); ctx.fill();
    /* distant hills */
    ctx.fillStyle = rest ? "#a9b39b" : "#b3c69a";
    ctx.beginPath(); ctx.moveTo(0, 470);
    ctx.quadraticCurveTo(180, 392, 380, 452); ctx.quadraticCurveTo(580, 512, 760, 446);
    ctx.quadraticCurveTo(880, 404, 960, 448); ctx.lineTo(960, 640); ctx.lineTo(0, 640); ctx.closePath(); ctx.fill();
    ctx.fillStyle = rest ? "#97a487" : "#9db985";
    ctx.beginPath(); ctx.moveTo(0, 522);
    ctx.quadraticCurveTo(260, 462, 520, 516); ctx.quadraticCurveTo(760, 562, 960, 512);
    ctx.lineTo(960, 640); ctx.lineTo(0, 640); ctx.closePath(); ctx.fill();

    /* camera: zoom out as an unpruned tree sprawls, so sprawl stays visible */
    var zoom = Math.max(0.74, Math.min(1, 240 / Math.max(240, sim.size)));
    var baseX = W / 2, soilY = 512;
    ctx.save();
    ctx.translate(baseX, soilY); ctx.scale(zoom, zoom); ctx.translate(-baseX, -soilY);

    var trunkH = sim.policy === "bonsai" ? 258 : 258 + Math.min(120, Math.max(0, sim.size - 95) * 0.35);
    var trunkTop = soilY - trunkH;

    /* bench */
    ctx.fillStyle = "#8a6a48"; ctx.fillRect(baseX - 330, soilY + 74, 660, 16);
    ctx.fillStyle = "#75573a";
    ctx.fillRect(baseX - 300, soilY + 90, 22, 52); ctx.fillRect(baseX + 278, soilY + 90, 22, 52);
    ctx.fillStyle = "rgba(90,70,45,0.25)";
    ctx.beginPath(); ctx.ellipse(baseX, soilY + 76, 250, 13, 0, 0, Math.PI * 2); ctx.fill();

    /* pot — grows a step at each repot; cracks when roots bind unpruned */
    var potScale = sim.policy === "bonsai" ? 1 + sim.repots * 0.09 : 1;
    var pw = 300 * potScale, ph = 78 * Math.min(1.25, potScale);
    var potTop = soilY + 2, potBot = potTop + ph;
    var repotEvent = sim.events.some(function (e) { return e.type === "repot"; });
    if (repotEvent && !reducedMotion) {
      var pulse = Math.max(0, 1 - (now - tickChangedAt) / 900);
      ctx.strokeStyle = "rgba(176,112,58," + (0.75 * pulse) + ")"; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.ellipse(baseX, potTop + ph / 2, pw * 0.62 + (1 - pulse) * 34, ph * 0.72 + (1 - pulse) * 18, 0, 0, Math.PI * 2); ctx.stroke();
    }
    var potGrad = ctx.createLinearGradient(baseX - pw / 2, 0, baseX + pw / 2, 0);
    potGrad.addColorStop(0, "#7c4a30"); potGrad.addColorStop(0.35, "#a3663f");
    potGrad.addColorStop(0.62, "#93582f"); potGrad.addColorStop(1, "#6f4028");
    ctx.fillStyle = potGrad;
    ctx.beginPath();
    ctx.moveTo(baseX - pw / 2, potTop); ctx.lineTo(baseX + pw / 2, potTop);
    ctx.lineTo(baseX + pw / 2 - 34, potBot); ctx.lineTo(baseX - pw / 2 + 34, potBot);
    ctx.closePath(); ctx.fill();
    /* rim */
    ctx.fillStyle = "#b57a4c";
    ctx.beginPath(); ctx.ellipse(baseX, potTop, pw / 2 + 8, 17, 0, 0, Math.PI * 2); ctx.fill();
    /* soil */
    ctx.fillStyle = "#4a3524";
    ctx.beginPath(); ctx.ellipse(baseX, potTop - 2, pw / 2 - 4, 14.5, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#5d4630";
    for (var p = 0; p < 26; p++) {
      var pa = hash01(p * 41 + sim.repots * 7), pb = hash01(p * 53 + 2);
      ctx.beginPath();
      ctx.ellipse(baseX + (pa - 0.5) * (pw - 50), potTop - 2 + (pb - 0.5) * 17, 3 + pa * 5, 2 + pb * 2.4, pa, 0, Math.PI * 2);
      ctx.fill();
    }
    /* moss */
    ctx.fillStyle = rest ? "#7d8f4a" : "#4a7d44";
    for (var m = 0; m < 7; m++) {
      var ma = hash01(m * 67 + 4);
      ctx.beginPath();
      ctx.ellipse(baseX + (ma - 0.5) * (pw - 90), potTop - 5 + hash01(m * 71) * 8, 17 + ma * 15, 4.6, 0, 0, Math.PI * 2);
      ctx.fill();
    }
    /* root cutaway window on the pot front: root mass fills it */
    var winX = baseX, winY = potTop + ph * 0.56, winRx = pw * 0.30, winRy = ph * 0.30;
    ctx.save();
    ctx.beginPath(); ctx.ellipse(winX, winY, winRx, winRy, 0, 0, Math.PI * 2); ctx.clip();
    ctx.fillStyle = "#3c2a1c"; ctx.fillRect(winX - winRx, winY - winRy, winRx * 2, winRy * 2);
    var rootLines = Math.round(6 + sim.rootBound * 34);
    ctx.strokeStyle = "#c9a877"; ctx.lineCap = "round";
    for (var r = 0; r < rootLines; r++) {
      var ra = hash01(r * 37 + 1), rb = hash01(r * 43 + 6);
      ctx.lineWidth = 1.4 + ra * 2.2;
      ctx.globalAlpha = 0.55 + rb * 0.45;
      ctx.beginPath();
      ctx.moveTo(winX + (ra - 0.5) * winRx * 0.7, winY - winRy);
      ctx.bezierCurveTo(
        winX + (rb - 0.5) * winRx * 1.7, winY - winRy * 0.25,
        winX + (ra - 0.5) * winRx * 1.7, winY + winRy * 0.35,
        winX + (rb - 0.5) * winRx * 1.85, winY + winRy);
      ctx.stroke();
    }
    ctx.restore(); ctx.globalAlpha = 1;
    ctx.strokeStyle = "rgba(70,42,24,0.8)"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.ellipse(winX, winY, winRx, winRy, 0, 0, Math.PI * 2); ctx.stroke();
    if (sim.policy !== "bonsai" && sim.rootBound > 0.72) { /* cracked pot */
      ctx.strokeStyle = "rgba(40,24,14,0.85)"; ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(baseX - pw * 0.42, potTop + 6); ctx.lineTo(baseX - pw * 0.36, potTop + ph * 0.45);
      ctx.lineTo(baseX - pw * 0.44, potBot - 4); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(baseX + pw * 0.44, potTop + 10); ctx.lineTo(baseX + pw * 0.38, potTop + ph * 0.6); ctx.stroke();
    }
    /* pot feet */
    ctx.fillStyle = "#6f4028";
    ctx.fillRect(baseX - pw / 2 + 42, potBot, 30, 10); ctx.fillRect(baseX + pw / 2 - 72, potBot, 30, 10);

    /* surface roots (nebari) — more of them as root mass grows */
    ctx.strokeStyle = "#6b4a2f"; ctx.lineCap = "round";
    var nebari = 4 + Math.round(sim.rootBound * 5);
    for (var nb = 0; nb < nebari; nb++) {
      var na = (nb / Math.max(1, nebari - 1) - 0.5) * 2;
      ctx.lineWidth = 5.5 - Math.abs(na) * 2;
      ctx.beginPath(); ctx.moveTo(baseX + na * 13, soilY - 16);
      ctx.quadraticCurveTo(baseX + na * 58, soilY - 4, baseX + na * (92 + sim.rootBound * 46), soilY + 3);
      ctx.stroke();
    }

    /* trunk: tapered, gently curved */
    var baseHalf = sim.policy === "bonsai" ? 27 : 27 + Math.min(20, Math.max(0, sim.size - 95) * 0.05);
    var topHalf = 6;
    function trunkX(frac) { return baseX + Math.sin(frac * 2.4) * 26 * frac; }
    ctx.fillStyle = "#6b4a2f";
    ctx.beginPath();
    ctx.moveTo(baseX - baseHalf - 9, soilY + 2);
    for (var s = 0; s <= 10; s++) {
      var f = s / 10, half = baseHalf * (1 - f) + topHalf * f;
      ctx.lineTo(trunkX(f) - half, soilY - trunkH * f);
    }
    for (var s2 = 10; s2 >= 0; s2--) {
      var f2 = s2 / 10, half2 = baseHalf * (1 - f2) + topHalf * f2;
      ctx.lineTo(trunkX(f2) + half2, soilY - trunkH * f2);
    }
    ctx.lineTo(baseX + baseHalf + 9, soilY + 2);
    ctx.closePath(); ctx.fill();
    /* bark shading + fissures */
    ctx.strokeStyle = "rgba(66,42,24,0.55)"; ctx.lineWidth = 2;
    for (var bk = 0; bk < 6; bk++) {
      var off = (bk / 5 - 0.5) * 1.5;
      ctx.beginPath();
      for (var bs = 0; bs <= 8; bs++) {
        var bf = bs / 8, bh = (baseHalf * (1 - bf) + topHalf * bf) * off;
        var bx = trunkX(bf) + bh, by = soilY - trunkH * bf;
        if (bs === 0) ctx.moveTo(bx, by); else ctx.lineTo(bx, by);
      }
      ctx.stroke();
    }
    ctx.fillStyle = "rgba(255,235,200,0.20)";
    ctx.beginPath(); ctx.ellipse(baseX - baseHalf * 0.42, soilY - trunkH * 0.42, 7, trunkH * 0.34, 0.1, 0, Math.PI * 2); ctx.fill();

    /* copper wiring spiral on the trunk (bonsai only) */
    if (sim.policy === "bonsai") {
      ctx.strokeStyle = "#b0703a"; ctx.lineWidth = 3; ctx.lineCap = "round";
      ctx.beginPath();
      for (var wy = 0; wy <= 44; wy++) {
        var wf = wy / 44;
        var whalf = (baseHalf * (1 - wf) + topHalf * wf) + 2.5;
        var wx = trunkX(wf) + Math.sin(wf * Math.PI * 9) * whalf;
        var wyy = soilY - 8 - (trunkH - 26) * wf;
        if (wy === 0) ctx.moveTo(wx, wyy); else ctx.lineTo(wx, wyy);
      }
      ctx.stroke();
    }

    /* branches, lowest first so pads layer naturally */
    var drawn = sim.branches;
    var drawCap = sim.policy === "bonsai" ? 34 : 110;
    if (drawn.length > drawCap) { /* draw the largest branches; counters still count every one */
      drawn = drawn.slice().sort(function (a, b) { return b.size - a.size; }).slice(0, drawCap);
    }
    var sorted = drawn.slice().sort(function (a, b) {
      return hash01(a.id * 7 + 1) - hash01(b.id * 7 + 1);
    });
    sorted.forEach(function (br) {
      drawBranch(sim, br, branchGeom(br, sim, trunkTop, baseX, soilY), 1, 0, 0);
    });
    /* apex pad */
    foliage(sim, trunkX(1), trunkTop - 8, sim.policy === "bonsai" ? 1.15 : 0.9, 777);

    /* pruning cuts: pale cut faces + the severed branch falling */
    var progress = reducedMotion ? 1 : Math.min(1, (now - tickChangedAt) / 850);
    sim.events.forEach(function (e) {
      if (e.type !== "prune" || !e.branch) return;
      var g = branchGeom(e.branch, sim, trunkTop, baseX, soilY);
      ctx.fillStyle = "#e8d9b0"; ctx.strokeStyle = "#8a6a48"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.ellipse(g.ax, g.ay, 7, 5, 0.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      if (progress < 1) {
        drawBranch(sim, e.branch, g, 1 - progress * 0.85,
          progress * progress * 215, progress * 0.55 * g.side);
      }
    });
    if (sim.events.some(function (e) { return e.type === "rewrite"; })) {
      ctx.fillStyle = "#e8d9b0"; ctx.strokeStyle = "#8a6a48"; ctx.lineWidth = 2;
      [[-0.35, 0.55], [0.4, 0.72], [-0.2, 0.86]].forEach(function (pos) {
        ctx.beginPath();
        ctx.ellipse(trunkX(pos[1]) + pos[0] * 30, soilY - trunkH * pos[1], 11, 7.5, 0.4, 0, Math.PI * 2);
        ctx.fill(); ctx.stroke();
      });
    }
    ctx.restore(); /* un-zoom */

    /* season + policy label chip (words, not colour alone) */
    var label = (rest ? "Season: REST — growth slows, health recovers, pruning is cheaper"
                      : "Season: GROWTH — branches extend under feature pressure");
    ctx.font = "600 16px system-ui, sans-serif";
    var tw = ctx.measureText(label).width;
    ctx.fillStyle = "rgba(255,253,244,0.92)";
    ctx.strokeStyle = "#b9ab82"; ctx.lineWidth = 1.4;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(16, 14, tw + 28, 36, 18); else ctx.rect(16, 14, tw + 28, 36);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#22301f"; ctx.textBaseline = "middle";
    ctx.fillText(label, 30, 33);
    /* root label near pot */
    ctx.font = "600 14.5px system-ui, sans-serif";
    var rootText = "Root mass in pot: " + Math.round(sim.rootBound * 100) + "% bound" +
      (sim.policy === "bonsai" ? " (repots at 88%)" : sim.rootBound > 0.72 ? " — pot is cracking" : "");
    var rw = ctx.measureText(rootText).width;
    ctx.fillStyle = "rgba(255,253,244,0.92)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(W / 2 - rw / 2 - 14, H - 44, rw + 28, 32, 16);
    else ctx.rect(W / 2 - rw / 2 - 14, H - 44, rw + 28, 32);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#22301f";
    ctx.fillText(rootText, W / 2 - rw / 2, H - 27);
    ctx.textBaseline = "alphabetic";
  }

  function drawSpark(histories) {
    var w = spark.width, h = spark.height;
    sctx.clearRect(0, 0, w, h);
    var max = 120;
    POLICIES.forEach(function (p) {
      histories[p].forEach(function (v) { if (v > max) max = v; });
    });
    sctx.strokeStyle = "#d8cfb4"; sctx.lineWidth = 1;
    sctx.beginPath(); sctx.moveTo(8, h - 22); sctx.lineTo(w - 8, h - 22); sctx.stroke();
    sctx.fillStyle = "#5c6b57"; sctx.font = "15px system-ui, sans-serif";
    sctx.fillText("tick 0", 8, h - 5);
    var endLabel = "tick " + TICKS;
    sctx.fillText(endLabel, w - 8 - sctx.measureText(endLabel).width, h - 5);
    sctx.fillText("size " + Math.round(max), 8, 17);
    var colours = { bonsai: "#2e6b3e", unpruned: "#93392b", rewrite: "#1d5fb8" };
    POLICIES.forEach(function (p) {
      var hist = histories[p];
      if (!hist.length) return;
      sctx.strokeStyle = colours[p];
      sctx.lineWidth = p === state.policy ? 3.4 : 2;
      sctx.beginPath();
      hist.forEach(function (v, i) {
        var x = 8 + (w - 16) * (i / (TICKS - 1));
        var y = (h - 30) - (h - 52) * (v / max);
        if (i === 0) sctx.moveTo(x, y); else sctx.lineTo(x, y);
      });
      sctx.stroke();
    });
  }

  /* ---------- narration + counters ---------- */
  function narrate(sim) {
    var parts = [];
    var prunes = sim.events.filter(function (e) { return e.type === "prune"; });
    if (prunes.length) {
      var lostNow = prunes.reduce(function (s, e) { return s + e.value; }, 0);
      parts.push("Pruned " + prunes.length + (prunes.length === 1 ? " low-density branch" : " low-density branches") +
        " to stay in the pot (value " + lostNow.toFixed(1) + " cut away this tick; watch it fall).");
    }
    var rejects = sim.events.filter(function (e) { return e.type === "reject"; });
    if (rejects.length) {
      var rejNow = rejects.reduce(function (s, e) { return s + e.value; }, 0);
      parts.push("Rejected " + rejects.length + (rejects.length === 1 ? " feature" : " features") +
        " worth " + rejNow.toFixed(1) + " — " + rejects[0].why + ". That value is gone, and counted.");
    }
    sim.events.forEach(function (e) {
      if (e.type === "prune" || e.type === "reject") return;
      else if (e.type === "wire") parts.push("Paid " + e.cost.toFixed(1) + " to re-wire the branches into shape.");
      else if (e.type === "repot") parts.push("Roots bound: repotted into a larger pot (target size now " + sim.pot + "). Migration cost paid, health dipped.");
      else if (e.type === "rootprune") parts.push("Root pruning: dependency mass cut back; small health dip now, room to grow after.");
      else if (e.type === "rewrite") parts.push("REWRITE #" + e.count + ": cut back to a stump. Value " + e.lost.toFixed(1) + " thrown away, large one-off cost, health reset high.");
      else if (e.type === "incident") parts.push("Incident: size and poor shape/health caused a failure (cost 6).");
    });
    if (!parts.length) {
      if (sim.tick === 0) parts.push("A young tree, seed " + sim.seed + ". Press Play — every policy will face the identical trace of feature requests.");
      else if (sim.policy === "bonsai") parts.push(sim.season === "rest"
        ? "Rest season: growth slows, health recovers, pruning is cheaper."
        : "Growth season: new features arrive; the pot target is " + sim.pot + ".");
      else if (sim.policy === "unpruned") parts.push("Everything is accepted. Size " + fmt(sim.size) + ", health " + healthWord(sim.health) + " — maintenance grows faster than size.");
      else parts.push("Growing wild until size or health forces the next rewrite. Size " + fmt(sim.size) + ", health " + healthWord(sim.health) + ".");
    }
    if (sim.tick >= TICKS) parts.push("End of the " + TICKS + "-tick trace. Reset, change the seed, or switch policy to replay the same requests.");
    return parts.join(" ");
  }

  function refresh(now) {
    current = simulate(state.policy, state.scenario, state.seed, state.tick);
    var sim = current;
    draw(sim, now || performance.now());

    $("counter-title").textContent = "Counters — " + state.policy + " policy, " +
      SCENARIOS[state.scenario].label.toLowerCase() + ", seed " + state.seed;
    $("c-tick").textContent = sim.tick + " / " + TICKS;
    $("c-season").textContent = sim.season + (sim.season === "rest" ? " (recover)" : " (extend)");
    $("c-size").textContent = fmt(sim.size) + (state.policy === "bonsai" ? " (pot " + sim.pot + ")" : " (no pot limit)");
    $("c-branches").textContent = fmt(sim.branches.length);
    $("c-health").textContent = Math.round(sim.health * 100) + "% — " + healthWord(sim.health);
    $("c-delivered").textContent = fmt(sim.delivered);
    $("c-rejected").textContent = fmt(sim.rejected);
    $("c-pruned").textContent = fmt(sim.prunedValue);
    $("c-pruned-count").textContent = fmt(sim.prunedCount);
    $("c-cost").textContent = fmt(sim.cost);
    $("c-incidents").textContent = fmt(sim.incidents);
    $("c-repots").textContent = sim.repots + " repots / " + sim.rewrites + " rewrites";
    $("root-meter").style.width = Math.round(sim.rootBound * 100) + "%";
    $("root-label").textContent = "Root-bound " + Math.round(sim.rootBound * 100) + "% — " +
      (sim.rootBound > 0.85 ? "roots are binding; repot or crack."
        : sim.rootBound > 0.6 ? "roots are filling the pot."
        : "roots have room.");
    $("status").innerHTML = "";
    var strong = document.createElement("strong");
    strong.textContent = "Status — tick " + sim.tick + ", " + sim.season + " season. ";
    $("status").appendChild(strong);
    $("status").appendChild(document.createTextNode(narrate(sim)));

    /* comparison table + chart: all policies on the same trace */
    var histories = {}, tbody = $("compare").querySelector("tbody");
    tbody.innerHTML = "";
    POLICIES.forEach(function (p) {
      var r = p === state.policy ? sim : simulate(p, state.scenario, state.seed, state.tick);
      histories[p] = r.history;
      var tr = document.createElement("tr");
      if (p === state.policy) tr.className = "current";
      [p, fmt(r.size), fmt(r.delivered), fmt(r.cost),
       Math.round(r.health * 100) + "% " + healthWord(r.health)].forEach(function (cell) {
        var td = document.createElement("td"); td.textContent = cell; tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    drawSpark(histories);
  }

  /* ---------- controls ---------- */
  function setPressed(selector, attr, value) {
    document.querySelectorAll(selector).forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute(attr) === value ? "true" : "false");
    });
  }
  function setPolicy(p) {
    state.policy = p; setPressed("[data-policy]", "data-policy", p);
    tickChangedAt = performance.now(); refresh();
  }
  function setScenario(s) {
    state.scenario = s; setPressed("[data-scenario]", "data-scenario", s);
    state.tick = 0; tickChangedAt = performance.now(); refresh();
  }
  function setPlaying(on) {
    if (on && state.tick >= TICKS) state.tick = 0;
    state.playing = on;
    $("play").textContent = on ? "Pause" : (state.tick >= TICKS ? "Replay" : "Play");
    $("play").setAttribute("aria-pressed", on ? "true" : "false");
    lastAdvance = performance.now();
  }
  function step() {
    if (state.tick < TICKS) state.tick += 1;
    tickChangedAt = performance.now();
    if (state.tick >= TICKS) setPlaying(false);
    refresh();
  }
  function reset() {
    setPlaying(false); state.tick = 0; tickChangedAt = performance.now(); refresh();
  }

  document.querySelectorAll("[data-policy]").forEach(function (btn) {
    btn.addEventListener("click", function () { setPolicy(btn.getAttribute("data-policy")); });
  });
  document.querySelectorAll("[data-scenario]").forEach(function (btn) {
    btn.addEventListener("click", function () { setScenario(btn.getAttribute("data-scenario")); });
  });
  $("play").addEventListener("click", function () { setPlaying(!state.playing); });
  $("step").addEventListener("click", function () { setPlaying(false); step(); });
  $("reset").addEventListener("click", reset);
  $("apply-seed").addEventListener("click", function () {
    var v = parseInt($("seed").value, 10);
    if (isFinite(v) && v > 0) { state.seed = v; reset(); }
  });

  document.addEventListener("keydown", function (ev) {
    var tag = (ev.target && ev.target.tagName) || "";
    if (tag === "INPUT" || tag === "TEXTAREA" || ev.metaKey || ev.ctrlKey || ev.altKey) return;
    if (ev.code === "Space" && tag !== "BUTTON") { ev.preventDefault(); setPlaying(!state.playing); }
    else if (ev.key === "ArrowRight") { ev.preventDefault(); setPlaying(false); step(); }
    else if (ev.key === "r" || ev.key === "R") reset();
    else if (ev.key === "1") setPolicy("bonsai");
    else if (ev.key === "2") setPolicy("unpruned");
    else if (ev.key === "3") setPolicy("rewrite");
  });

  /* animation loop: advance ticks while playing; redraw for falling cuts */
  function frame(now) {
    if (state.playing && now - lastAdvance > 420) {
      lastAdvance = now;
      if (state.tick < TICKS) { state.tick += 1; tickChangedAt = now; refresh(now); }
      if (state.tick >= TICKS) setPlaying(false);
    } else if (!reducedMotion && current && now - tickChangedAt < 950 &&
               current.events.some(function (e) { return e.type === "prune" || e.type === "repot"; })) {
      draw(current, now);
    }
    requestAnimationFrame(frame);
  }

  /* exposed for render checks / curious consoles; read-only by convention */
  window.__bonsai = {
    simulate: simulate, state: state,
    jump: function (policy, scenario, tick) {
      if (policy) setPolicy(policy);
      if (scenario) { state.scenario = scenario; setPressed("[data-scenario]", "data-scenario", scenario); }
      state.tick = Math.max(0, Math.min(TICKS, tick || 0));
      setPlaying(false); tickChangedAt = performance.now() - 2000; refresh();
      return { size: current.size, branches: current.branches.length, health: current.health,
               delivered: current.delivered, rejected: current.rejected,
               prunedValue: current.prunedValue, cost: current.cost,
               repots: current.repots, rewrites: current.rewrites, season: current.season };
    }
  };

  refresh();
  requestAnimationFrame(function () {
    $("loading").hidden = true;
    if (!reducedMotion) setPlaying(true); /* reduced-motion: wait for Play */
    requestAnimationFrame(frame);
  });
})();
