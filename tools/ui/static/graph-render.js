/*
 * The thread graph's look (thread viewer brief 1, T9b, Amendment 2). The reference is the prototype Joe approved,
 * docs/briefs/architecture/thread-viewer-assets/prototype-2026-12-01.html; its drawing is carried over here, fed by computed data instead of
 * hand-placed coordinates. Two canvases: a WebGL fragment shader draws the night sky at half resolution (the CSS gradient stands in without
 * WebGL), and a 2D canvas draws the scene with additive blending for glow, particles and the thread. app.js owns the state and the frame
 * loop and hands each frame here; FreyjaLogic places the labels. Nothing here decides what a record is or what light it has.
 */
(function () {
  "use strict";
  const L = window.FreyjaLogic;
  const GOLD = "#c9a45c", INK = "#ece5d2", MUTE = "#9a947f", HOT = "#f1d48c", NEUTRAL = "#8b8a94";
  const C = L.LIGHT_COLOUR;
  const SERIF = '"Cormorant Garamond", Georgia, serif';

  /* ---- the sky */
  const VS = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";
  const FS = `precision mediump float;uniform vec2 R;uniform float T;
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec2 h2(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float stars(vec2 fc,float cell,float dens,float rad,float seed){vec2 k=floor(fc/cell),c=k+seed;if(h1(c+11.3)>dens)return 0.;vec2 r=h2(c);vec2 sp=(k+.15+.7*r)*cell;float d=length(fc-sp);float b=.2+.8*pow(h1(c+5.1),3.);float tw=.65+.35*sin(T*(.3+1.7*r.x)+r.y*6.283);return b*tw*smoothstep(rad*(.55+b),0.,d);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*n(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return v;}
void main(){vec2 p=(gl_FragCoord.xy-.5*R)/R.y;float t=T*.012;float q=fbm(p*1.7+vec2(t,-t*.6));float w=fbm(p*3.1+q*1.7-vec2(t*.4,0.));
vec3 c=vec3(.014,.02,.05);c+=vec3(.11,.07,.24)*smoothstep(.38,.86,w);c+=vec3(.04,.11,.25)*smoothstep(.46,.96,q)*.85;
c+=vec3(.30,.21,.09)*pow(smoothstep(.55,1.,w*q*1.7),2.)*.4;c*=mix(.4,1.,smoothstep(1.3,.15,length(p)));
vec2 fc=gl_FragCoord.xy;c+=vec3(.8,.86,1.)*stars(fc,8.,.16,1.1,0.)*.85+vec3(1.,.95,.86)*stars(fc,29.,.42,1.7,37.)*1.1+vec3(.7,.8,1.)*stars(fc,61.,.5,2.3,91.)*1.2;
gl_FragColor=vec4(c,1.);}`;

  function makeSky(canvas, allow) {
    let gl = null, uR, uT;
    if (allow) {
      try {
        gl = canvas.getContext("webgl", { antialias: false, alpha: false });
        if (gl) {
          const sh = (t, src) => { const o = gl.createShader(t); gl.shaderSource(o, src); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
          const pr = gl.createProgram();
          gl.attachShader(pr, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(pr); gl.useProgram(pr);
          const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
          const loc = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
          uR = gl.getUniformLocation(pr, "R"); uT = gl.getUniformLocation(pr, "T");
        }
      } catch (e) { gl = null; }
    }
    canvas.classList.toggle("nogl", !gl);
    return {
      gl: !!gl,
      resize(w, h) { if (!gl) return; canvas.width = Math.max(1, Math.round(w / 2)); canvas.height = Math.max(1, Math.round(h / 2)); gl.viewport(0, 0, canvas.width, canvas.height); },
      draw(T) { if (!gl) return; gl.uniform2f(uR, canvas.width, canvas.height); gl.uniform1f(uT, T); gl.drawArrays(gl.TRIANGLES, 0, 3); },
    };
  }

  /* ---- colour */
  function hex(h) { const v = parseInt(h.slice(1), 16); return [v >> 16, (v >> 8) & 255, v & 255]; }
  function lighten(h, f) { const [r, g, b] = hex(h), m = (x) => Math.round(x + (255 - x) * f); return `rgb(${m(r)},${m(g)},${m(b)})`; }

  /* ---- sprites: glow by colour, and each form by its size, so a frame draws images, not paths */
  function canvas2(w, h) { const c = document.createElement("canvas"); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; }
  const glowCache = {};
  function glowSprite(col) {
    if (glowCache[col]) return glowCache[col];
    const c = canvas2(128, 128), g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, col); r.addColorStop(0.22, col + "aa"); r.addColorStop(0.5, col + "33"); r.addColorStop(1, col + "00");
    g.fillStyle = r; g.fillRect(0, 0, 128, 128);
    return (glowCache[col] = c);
  }
  const formCache = new Map();
  function form(key, R, dpr, paint) { // R: css px; drawn at device pixels, keyed by a 0.5 px bucket
    const b = Math.max(0.5, Math.round(R * 2) / 2), k = key + "|" + b + "|" + dpr;
    let c = formCache.get(k);
    if (!c) {
      const pad = 3, size = (b + pad) * 2 * dpr;
      c = canvas2(size, size);
      const g = c.getContext("2d");
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      paint(g, b + pad, b + pad, b);
      c.half = b + pad;
      if (formCache.size > 4000) formCache.clear();
      formCache.set(k, c);
    }
    return c;
  }
  function circ(g, x, y, r) { g.beginPath(); g.arc(x, y, Math.max(0.1, r), 0, Math.PI * 2); }
  function paintMedallion(reg) {
    return (g, x, y, R) => {
      let gr = g.createRadialGradient(x - R * 0.3, y - R * 0.35, R * 0.1, x, y, R);
      gr.addColorStop(0, "#1f2946"); gr.addColorStop(1, "#080c1a");
      g.fillStyle = gr; circ(g, x, y, R); g.fill(); g.strokeStyle = GOLD; g.lineWidth = 1.3; g.stroke();
      const r2 = R * (R > 10 ? 0.56 : 0.7);
      gr = g.createRadialGradient(x - r2 * 0.35, y - r2 * 0.4, r2 * 0.05, x, y, r2);
      gr.addColorStop(0, lighten(reg, 0.55)); gr.addColorStop(0.55, reg); gr.addColorStop(1, "#140b1a");
      g.fillStyle = gr; circ(g, x, y, r2); g.fill();
      if (R > 10) { g.strokeStyle = GOLD; g.lineWidth = 0.7; g.globalAlpha = 0.7; g.stroke(); g.globalAlpha = 1; }
      g.globalAlpha = 0.4; g.fillStyle = "#fff"; g.beginPath(); g.ellipse(x - r2 * 0.3, y - r2 * 0.4, r2 * 0.32, r2 * 0.17, -0.5, 0, Math.PI * 2); g.fill(); g.globalAlpha = 1;
    };
  }
  function paintTicks(g, x, y, R) { // a medallion's graduations: their own sprite, so they can turn
    if (R <= 10) return;
    g.strokeStyle = GOLD; g.lineWidth = 0.8; g.beginPath();
    for (let i = 0; i < 36; i++) { const an = i * Math.PI / 18, l = i % 3 ? 2.5 : 4.6; g.moveTo(x + Math.cos(an) * (R - 1.5), y + Math.sin(an) * (R - 1.5)); g.lineTo(x + Math.cos(an) * (R - 1.5 - l), y + Math.sin(an) * (R - 1.5 - l)); }
    g.globalAlpha = 0.7; g.stroke(); g.globalAlpha = 1;
  }
  function paintJoint(reg) { return (g, x, y, R) => { g.fillStyle = "#080c1a"; circ(g, x, y, R); g.fill(); g.strokeStyle = GOLD; g.lineWidth = 1.4; g.stroke(); g.fillStyle = lighten(reg, 0.2); circ(g, x, y, R * 0.4); g.fill(); }; }
  function paintStar(g, x, y, R) {
    const s = R * 0.9; g.fillStyle = "#f4eeff"; g.beginPath();
    for (let i = 0; i < 8; i++) { const an = i * Math.PI / 4 - Math.PI / 2, r = i % 2 ? s * 0.42 : s * 1.7; const px = x + Math.cos(an) * r, py = y + Math.sin(an) * r; i ? g.lineTo(px, py) : g.moveTo(px, py); }
    g.closePath(); g.fill();
  }
  function paintGem(g, x, y, R) {
    g.save(); g.translate(x, y); g.rotate(Math.PI / 4);
    const gr = g.createLinearGradient(-R, -R, R, R); gr.addColorStop(0, "#eef3f8"); gr.addColorStop(0.5, "#8d9db0"); gr.addColorStop(1, "#2a3240");
    g.fillStyle = gr; g.fillRect(-R * 0.72, -R * 0.72, R * 1.44, R * 1.44); g.strokeStyle = GOLD; g.lineWidth = 1; g.strokeRect(-R * 0.72, -R * 0.72, R * 1.44, R * 1.44); g.restore();
  }
  function paintDiamond(g, x, y, R) {
    g.beginPath(); g.moveTo(x, y - R); g.lineTo(x + R, y); g.lineTo(x, y + R); g.lineTo(x - R, y); g.closePath();
    g.fillStyle = "#0d1328"; g.fill(); g.strokeStyle = GOLD; g.lineWidth = 1.4; g.stroke();
  }
  function paintBead(g, x, y, R) { g.fillStyle = "#0d1328"; circ(g, x, y, R); g.fill(); g.strokeStyle = GOLD; g.lineWidth = 1.1; g.stroke(); circ(g, x, y, R * 0.35); g.fillStyle = HOT; g.fill(); }
  function paintArmillary(empty) { // the still part: the dark ground, the inner ring and the centre
    return (g, x, y, R) => {
      if (empty) return;
      g.fillStyle = "#080c1a"; circ(g, x, y, R); g.fill(); g.strokeStyle = GOLD; g.lineWidth = 0.8; circ(g, x, y, R * 0.55); g.stroke();
      g.fillStyle = "#f3dfa8"; circ(g, x, y, R * 0.16); g.fill();
    };
  }
  function paintArmillaryOuter(empty) { // the turning part: the outer ring and the tilted band (a dashed ring for an empty station)
    return (g, x, y, R) => {
      if (empty) { g.setLineDash([3, 4]); g.strokeStyle = "#6f6b78"; g.lineWidth = 1.2; circ(g, x, y, R * 0.8); g.stroke(); g.setLineDash([]); return; }
      g.strokeStyle = GOLD; g.lineWidth = 1.3; circ(g, x, y, R); g.stroke();
      g.lineWidth = 0.8; g.beginPath(); g.ellipse(x, y, R, R * 0.32, -0.6, 0, Math.PI * 2); g.stroke();
    };
  }
  /** A record's slow turn: its own phase and direction from its id, a full turn in about two minutes. */
  function spinOf(key) { let h = 2166136261; for (let i = 0; i < key.length; i++) { h ^= key.charCodeAt(i); h = Math.imul(h, 16777619); } return { ph: ((h >>> 0) % 6283) / 1000, dir: h & 1 ? 1 : -1 }; }
  const SPIN = 0.05; // rad/s

  /* ---- labels: requests in, FreyjaLogic.placeLabels decides, drawn here */
  const widthCache = new Map();
  function measure(ctx, font, text) {
    const k = font + "|" + text;
    let w = widthCache.get(k);
    if (w === undefined) { ctx.font = font; w = ctx.measureText(text).width; if (widthCache.size > 20000) widthCache.clear(); widthCache.set(k, w); }
    return w;
  }

  function create(sky, cv, opts) {
    opts = opts || {};
    const ctx = cv.getContext("2d");
    const SK = makeSky(sky, opts.webgl !== false);
    let W = 0, H = 0, dpr = 1;
    const out = { gl: SK.gl, labels: { placed: [], hidden: [] }, discs: [] };
    const SKY_EVERY_S = 1 / 15; // a WebGL canvas keeps showing its last frame until it is drawn again
    let skyAt = -1;

    function resize(w, h) {
      W = w; H = h; dpr = Math.min(2, window.devicePixelRatio || 1);
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      SK.resize(w, h); skyAt = -1; // resizing clears it
    }
    function glow(x, y, r, col, a) { if (a <= 0.004 || r <= 0) return; ctx.globalAlpha = Math.min(1, a); ctx.drawImage(glowSprite(col), x - r, y - r, r * 2, r * 2); }
    function blit(c, x, y, a) { if (a <= 0.004) return; ctx.globalAlpha = Math.min(1, a); ctx.drawImage(c, x - c.half, y - c.half, c.width / dpr, c.height / dpr); }
    function blitTurned(c, x, y, a, angle) {
      if (a <= 0.004) return;
      ctx.save(); ctx.translate(x, y); ctx.rotate(angle); ctx.globalAlpha = Math.min(1, a); ctx.drawImage(c, -c.half, -c.half, c.width / dpr, c.height / dpr); ctx.restore();
    }
    const turn = (key, anim) => { const sp = spinOf(key); return sp.ph + sp.dir * SPIN * anim; };
    /* Ariadne's thread, drawn as a soft light in drifting cloud: each stretch of the spiral bends gently off the exact curve (never at a
       station), its core comes and goes along its length, and haze gathers round it. Smooth sums of sines stand in for noise. */
    const nz = (j, t, seed) => 0.5 + 0.28 * Math.sin(j * 0.37 + seed + t * 0.6) + 0.22 * Math.sin(j * 0.13 - seed * 1.7 - t * 0.35);
    function organic(pts, seed, t, k, amp) {
      const n = pts.length, out = [];
      for (let j = 0; j < n; j++) {
        const a = pts[Math.max(0, j - 1)], b = pts[Math.min(n - 1, j + 1)], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
        const env = Math.sin(Math.PI * j / Math.max(1, n - 1)), w = amp * k * env * (0.8 * Math.sin(seed + t * 0.12) + 0.45 * Math.sin(j * 0.045 + seed * 2.3 - t * 0.08));
        out.push([pts[j][0] - dy / L * w, pts[j][1] + dx / L * w]);
      }
      return out;
    }
    function softThread(pts, col, alpha, t, k, seed, flow, anim) {
      const n = pts.length;
      const line = (from, to) => { ctx.beginPath(); for (let j = from; j <= to; j++) (j === from ? ctx.moveTo : ctx.lineTo).call(ctx, pts[j][0], pts[j][1]); };
      ctx.globalCompositeOperation = "lighter"; ctx.lineCap = "round"; ctx.lineJoin = "round";
      for (let j = 0; j < n; j++) { // haze hugging the line
        const v = nz(j, t, seed), q = pts[j], dr = (v - 0.5) * 12 * k;
        glow(q[0] + dr, q[1] - dr * 0.6, (16 + 22 * v) * k, col, (0.04 + 0.08 * v) * alpha);
      }
      for (let j = 2; j < n; j += 5) { // drifting cloud either side of it
        const a = pts[Math.max(0, j - 1)], b = pts[Math.min(n - 1, j + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        const v = nz(j * 1.7, t * 0.7, seed + 9), side = Math.sin(j * 0.9 + seed + t * 0.2) * (10 + 18 * v) * k;
        glow(pts[j][0] - (b[1] - a[1]) / L * side, pts[j][1] + (b[0] - a[0]) / L * side, (28 + 26 * v) * k, col, (0.025 + 0.04 * v) * alpha);
      }
      ctx.strokeStyle = col;
      line(0, n - 1); ctx.globalAlpha = 0.04 * alpha; ctx.lineWidth = 18 * k; ctx.stroke(); ctx.globalAlpha = 0.09 * alpha; ctx.lineWidth = 7 * k; ctx.stroke();
      ctx.lineCap = "butt";
      for (let j = 0; j < n - 1; j++) { // the core: clear in places, lost in the haze in others (butt ends, so no beads where pieces meet)
        const v = nz(j + 0.5, t * 1.3, seed + 4);
        line(j, j + 1); ctx.globalAlpha = (0.1 + 0.6 * v * v) * alpha; ctx.lineWidth = 0.7 + 1.2 * v; ctx.stroke();
      }
      if (flow) for (let q = 0; q < 4; q++) { // light flowing outward: a few soft motes, each at its own pace, brightening and fading as they go
        const speed = 0.025 + 0.02 * ((Math.sin(seed * 3.1 + q * 7.7) + 1) / 2), f = (anim * speed + q * 0.29 + seed * 0.11) % 1;
        const x = f * (n - 1), i0 = Math.floor(x), i1 = Math.min(n - 1, i0 + 1), u = x - i0; // between samples, so the light glides
        const p = [pts[i0][0] + (pts[i1][0] - pts[i0][0]) * u, pts[i0][1] + (pts[i1][1] - pts[i0][1]) * u];
        const b = Math.sin(Math.PI * f) * (0.4 + 0.6 * nz(q * 5 + f * 3, t, seed));
        glow(p[0], p[1], (6 + 4 * b) * k, col, 0.55 * b * alpha);
      }
      ctx.globalCompositeOperation = "source-over"; ctx.lineCap = "butt"; ctx.lineJoin = "miter";
    }
    function curve(pts, bow) { // a curve through the points, each stretch bowed to one side as the prototype's arms
      ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) { const p = pts[i - 1], q = pts[i]; ctx.quadraticCurveTo((p[0] + q[0]) / 2 + (q[1] - p[1]) * bow, (p[1] + q[1]) / 2 - (q[0] - p[0]) * bow, q[0], q[1]); }
    }

    /** Draw one frame. F: the frame app.js builds (see buildFrame there). Returns the labels drawn and hidden. */
    function draw(F) {
      const T = F.t, anim = F.reduce ? 0 : T, s = F.s, o = 1 - s, k = F.k;
      if (F.reduce || !(T - skyAt < SKY_EVERY_S && T >= skyAt)) { SK.draw(F.reduce ? 20 : T); skyAt = T; } // the sky drifts slowly: 15 redraws a second are enough
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      ctx.globalAlpha = 1;
      const breathe = F.reduce ? 1 : 0.85 + 0.15 * Math.sin(T * 1.4);
      const A = F.alpha; // the reduced-motion fade
      const P = F.P;
      const dimOf = (id) => (F.keep && !F.keep.has(id) ? 0.2 : 1);

      /* orrery furniture: astrolabe rings, the belt, the arms, the ghost, meteor tails, links and paths */
      if (o > 0.01) {
        const oa = o * A, c = F.orr.centre;
        ctx.globalAlpha = 0.14 * oa; ctx.strokeStyle = GOLD; ctx.lineWidth = 0.8;
        for (const r of F.orr.astro) { circ(ctx, c[0], c[1], r); ctx.stroke(); }
        const rr = F.orr.astro[F.orr.astro.length - 1];
        ctx.beginPath();
        for (let i = 0; i < 120; i++) { const an = i * Math.PI / 60 + anim * SPIN * 0.4, l = i % 10 ? 4 : 9; ctx.moveTo(c[0] + Math.cos(an) * rr, c[1] + Math.sin(an) * rr); ctx.lineTo(c[0] + Math.cos(an) * (rr - l), c[1] + Math.sin(an) * (rr - l)); }
        ctx.stroke();
        const b = F.orr.belt;
        ctx.globalAlpha = 0.22 * oa; ctx.setLineDash([2, 7]); ctx.beginPath(); ctx.ellipse(b.cx, b.cy, b.a, b.b, 0, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
        for (const ring of F.orr.moonRings) { ctx.globalAlpha = 0.18 * oa * dimOf(ring.id); ctx.setLineDash([2, 5]); circ(ctx, ring.x, ring.y, ring.r); ctx.stroke(); }
        ctx.setLineDash([]);
        for (const g of F.orr.ghostArms) { // the left limbs, mirrored: decoration only, never picked or counted
          ctx.globalAlpha = 0.3 * oa; ctx.lineWidth = 1.1; ctx.strokeStyle = GOLD; ctx.setLineDash([4, 4]); curve(g, -0.18); ctx.stroke(); ctx.setLineDash([]);
        }
        for (const d of F.orr.ghost) {
          ctx.globalAlpha = 0.12 * oa; ctx.fillStyle = "#1f2946"; circ(ctx, d.x, d.y, d.r); ctx.fill();
          ctx.globalAlpha = 0.34 * oa; ctx.strokeStyle = GOLD; ctx.lineWidth = 1; ctx.stroke();
        }
        for (const pts of F.orr.arms) {
          curve(pts, 0.18);
          ctx.globalCompositeOperation = "lighter"; ctx.globalAlpha = 0.1 * oa; ctx.lineWidth = 9 * k; ctx.strokeStyle = "#d6b46a"; ctx.stroke();
          ctx.globalCompositeOperation = "source-over"; ctx.globalAlpha = 0.62 * oa * (F.focus ? 0.5 : 1); ctx.lineWidth = 1.4; ctx.strokeStyle = GOLD; ctx.stroke();
        }
        for (const l of F.orr.links) { ctx.globalAlpha = 0.9 * oa * dimOf(l.id); ctx.strokeStyle = HOT; ctx.lineWidth = l.id === F.hover || l.id === F.focus ? 3 : 2; ctx.beginPath(); ctx.moveTo(l.a[0], l.a[1]); ctx.lineTo(l.b[0], l.b[1]); ctx.stroke(); }
        for (const p of F.orr.paths) { ctx.globalAlpha = 0.55 * oa * dimOf(p.id); ctx.strokeStyle = "#cfd8e6"; ctx.lineWidth = p.id === F.hover || p.id === F.focus ? 2 : 1; ctx.setLineDash([5, 3]); ctx.beginPath(); p.pts.forEach((q, i) => (i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]))); ctx.stroke(); ctx.setLineDash([]); }
        for (const m of F.orr.meteors) { // a meteor's tail burns like a candle flame: tapered, swaying slowly, its length breathing
          const n = P[m.id];
          if (!n) continue;
          const dx = n.x - m.tail[0], dy = n.y - m.tail[1], Lm = Math.hypot(dx, dy) || 1, ux = dx / Lm, uy = dy / Lm, al = oa * dimOf(m.id), ph = m.phase * 6.283;
          const wd = (1.6 + m.energy / 300) * k;
          const breath = F.reduce ? 0 : 0.06 * Math.sin(anim * 1.3 + ph) + 0.03 * Math.sin(anim * 2.9 + ph * 1.7);
          const tl = Lm * (0.82 + breath), sway = F.reduce ? 0 : (0.07 * Math.sin(anim * 0.9 + ph) + 0.03 * Math.sin(anim * 2.1 + ph * 0.6)) * tl;
          const tx = n.x - ux * tl - uy * sway, ty = n.y - uy * tl + ux * sway; // the tip, swayed sideways
          const cx = n.x - ux * tl * 0.55 - uy * sway * 0.35, cy = n.y - uy * tl * 0.55 + ux * sway * 0.35;
          const flame = (w) => { // a tapered shape from the head to the tip
            ctx.beginPath();
            ctx.moveTo(n.x + uy * w, n.y - ux * w);
            ctx.quadraticCurveTo(cx + uy * w * 0.55, cy - ux * w * 0.55, tx, ty);
            ctx.quadraticCurveTo(cx - uy * w * 0.55, cy + ux * w * 0.55, n.x - uy * w, n.y + ux * w);
            ctx.closePath();
          };
          const fl = F.reduce ? 1 : 0.9 + 0.1 * Math.sin(anim * 1.7 + ph);
          ctx.globalCompositeOperation = "lighter";
          // an indistinct plume: overlapping soft lights along the swaying curve, each drifting, swelling and thinning on its own
          const along = (f) => { const i = 1 - f; return [i * i * n.x + 2 * i * f * cx + f * f * tx, i * i * n.y + 2 * i * f * cy + f * f * ty]; };
          for (let j = 0; j < 11; j++) {
            const f = (j + 0.5) / 11, q = along(f), tt = F.reduce ? 0 : anim;
            const v = 0.5 + 0.3 * Math.sin(j * 1.9 + ph + tt * 0.7) + 0.2 * Math.sin(j * 0.7 - ph * 1.3 + tt * 1.1);
            const off = (Math.sin(j * 2.3 + ph + tt * 0.5) * 0.6 + Math.sin(j * 0.9 - tt * 0.8) * 0.4) * wd * 2.2 * f;
            const r = wd * (3.2 - 1.6 * f) * (0.7 + 0.6 * v) + 2 * k;
            glow(q[0] - uy * off, q[1] + ux * off, r, j < 3 ? "#ece4ff" : "#c9bbff", (0.32 - 0.24 * f) * (0.6 + 0.5 * v) * al * fl);
          }
          ctx.fillStyle = "rgba(225,215,255,.5)"; ctx.globalAlpha = 0.16 * al * fl; flame(wd * 0.9); ctx.fill(); // a faint core, barely there
          glow(n.x, n.y, (7 + m.energy / 90) * k, "#e8deff", 0.5 * al * fl);
          ctx.globalCompositeOperation = "source-over";
        }
      }

      /* the thread: the spiral's stretches, the lead-in, spokes to beads, sparks on amber */
      if (s > 0.01) {
        const sa = s * A, th = F.thr;
        const tt = F.reduce ? 0 : T;
        for (const st of th.stretches) {
          const pts = organic(th.spiral(st.from, st.to), st.from * 1.9, tt, k, 12);
          if (st.state === "dark") { // unlit: a faint dotted trace that comes and goes
            ctx.strokeStyle = "#6a6676"; ctx.lineWidth = 1.1; ctx.setLineDash([2, 6]);
            for (let j = 0; j < pts.length - 1; j += 4) { ctx.globalAlpha = (0.15 + 0.4 * nz(j, tt, st.from)) * sa; ctx.beginPath(); ctx.moveTo(pts[j][0], pts[j][1]); for (let q = j + 1; q <= Math.min(pts.length - 1, j + 4); q++) ctx.lineTo(pts[q][0], pts[q][1]); ctx.stroke(); }
            ctx.setLineDash([]);
            continue;
          }
          const col = C[st.state], warm = st.state !== "blue";
          softThread(pts, col, sa * (warm && !F.reduce ? 0.85 + 0.15 * Math.sin(T * 0.9 + st.from) : 1), tt, k, st.from * 1.9, st.state === "blue", anim);
          if (warm && !F.reduce) { // a soft light drifting along an amber or red stretch
            const f = (anim * 0.12 + st.from * 0.13) % 1, x = f * (pts.length - 1), i0 = Math.floor(x), i1 = Math.min(pts.length - 1, i0 + 1), u = x - i0;
            const q = [pts[i0][0] + (pts[i1][0] - pts[i0][0]) * u, pts[i0][1] + (pts[i1][1] - pts[i0][1]) * u];
            ctx.globalCompositeOperation = "lighter"; glow(q[0], q[1], 13 * k, col, 0.4 * sa); ctx.globalCompositeOperation = "source-over";
          }
        }
        softThread(organic(th.lead, 0.7, tt, k, 5), th.stations[0].nonEmpty ? C.blue : "#5f5b6a", 0.45 * sa, tt, k, 0.7, false, anim);
        ctx.strokeStyle = GOLD; ctx.lineWidth = 0.6;
        for (const sp of th.spokes) { ctx.globalAlpha = 0.25 * sa * dimOf(sp.id); ctx.beginPath(); ctx.moveTo(sp.a[0], sp.a[1]); ctx.lineTo(sp.b[0], sp.b[1]); ctx.stroke(); }
      }

      /* relations of the focused record, with their type's name */
      for (const r of F.rel) {
        ctx.globalAlpha = 0.9 * A; ctx.strokeStyle = r.hot ? "#fff3d6" : HOT; ctx.lineWidth = r.hot ? 2.4 : 1.3;
        ctx.beginPath(); ctx.moveTo(r.a[0], r.a[1]); ctx.lineTo(r.b[0], r.b[1]); ctx.stroke();
      }
      /* consumes: slow blue particles from the consumed record to the consumer */
      if (!F.reduce && o > 0.01) {
        ctx.globalCompositeOperation = "lighter";
        for (const c of F.consumes) {
          const a = P[c.from], b = P[c.to];
          if (!a || !b) continue;
          const hot = F.focus && (c.from === F.focus || c.to === F.focus);
          for (let j = 0; j < 3; j++) { const f = (anim * 0.32 + j / 3 + c.phase) % 1; glow(a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, 5 * k, C.blue, 0.9 * o * A * (F.focus && !hot ? 0.25 : 1)); }
        }
        ctx.globalCompositeOperation = "source-over";
      }

      /* light: a breathing nimbus */
      ctx.globalCompositeOperation = "lighter";
      for (const n of F.nodes) {
        if (!n.light || n.vis < 0.02) continue;
        glow(n.x, n.y, Math.max(n.r, 4) * (n.kind === "segment" ? 3.3 : 3.8), C[n.light], 0.75 * breathe * n.vis * dimOf(n.id) * A);
      }
      for (const st of F.thr.stations) if (st.light && s > 0.01) glow(st.x, st.y, st.r * 3.4, C[st.light], 0.6 * breathe * s * A);
      for (const [i, p] of F.pulses.entries()) { // the what-if's origin: a gentle wavering halo, not a beacon
        const w1 = Math.sin(anim * 1.1 + i), w2 = Math.sin(anim * 0.8 + i * 2.1 + 1);
        glow(p.x, p.y, (p.r + 22 * k) * 1.4, C.amber, 0.12 * A);
        ctx.strokeStyle = C.amber; ctx.lineWidth = 1.1;
        ctx.globalAlpha = (0.26 + 0.08 * w1) * A; circ(ctx, p.x, p.y, p.r + (9 + 2.5 * w1) * k); ctx.stroke();
        ctx.globalAlpha = (0.13 + 0.05 * w2) * A; circ(ctx, p.x, p.y, p.r + (17 + 3 * w2) * k); ctx.stroke();
      }
      ctx.globalCompositeOperation = "source-over";

      /* the forms */
      if (s > 0.01) for (const st of F.thr.stations) {
        blit(form("stn" + (st.nonEmpty ? "" : "-empty"), st.r, dpr, paintArmillary(!st.nonEmpty)), st.x, st.y, s * A);
        blitTurned(form("stn-outer" + (st.nonEmpty ? "" : "-empty"), st.r, dpr, paintArmillaryOuter(!st.nonEmpty)), st.x, st.y, s * A, turn("station " + st.name, anim));
      }
      for (const n of F.nodes) {
        if (n.vis < 0.02 || n.r < 0.3) continue;
        const a = n.vis * dimOf(n.id) * A;
        if (n.kind === "segment" && !n.light) { ctx.globalAlpha = 0.5 * a; ctx.strokeStyle = "#4c4a58"; ctx.lineWidth = 1; circ(ctx, n.x, n.y, n.r + 5 * k); ctx.stroke(); }
        let c;
        if (n.kind === "segment") c = form("seg" + n.region, n.r, dpr, paintMedallion(n.region));
        else if (n.kind === "joint") c = form("jnt" + n.region, n.r, dpr, paintJoint(n.region));
        else if (n.kind === "load_case") c = form("star", n.r, dpr, paintStar);
        else if (n.kind === "part") c = form("gem", n.r, dpr, paintGem);
        else if (n.kind === "work_item") c = form("diamond", n.r, dpr, paintDiamond);
        else c = form("bead", n.r, dpr, paintBead);
        blit(c, n.x, n.y, a);
        if (n.kind === "segment") blitTurned(form("ticks", n.r, dpr, paintTicks), n.x, n.y, a, turn(n.id, anim));
        if (n.kind === "work_item" && n.r > 4) {
          ctx.globalAlpha = a; ctx.fillStyle = n.light ? C[n.light] : INK; ctx.font = `600 ${Math.max(11, n.r * 1.1)}px ${SERIF}`;
          ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(n.glyph || "", n.x, n.y + 1); ctx.textBaseline = "alphabetic";
        }
        if (n.id === F.focus || n.id === F.hover) { ctx.globalAlpha = A; ctx.strokeStyle = n.id === F.focus ? "#fff3d6" : HOT; ctx.lineWidth = n.id === F.focus ? 1.6 : 1; circ(ctx, n.x, n.y, n.r + 4); ctx.stroke(); }
      }
      if (s > 0.01) for (const st of F.thr.stations) if (st.stack) { // a collapsed station: its records stacked, with the count
        ctx.globalAlpha = s * A; ctx.fillStyle = "#0d1328"; circ(ctx, st.stack[0], st.stack[1], 11 * Math.max(0.8, k)); ctx.fill(); ctx.strokeStyle = GOLD; ctx.lineWidth = 1.2; ctx.stroke();
        ctx.fillStyle = HOT; ctx.font = `600 ${Math.round(12 + 2 * k)}px ${SERIF}`; ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.fillText(String(st.count), st.stack[0], st.stack[1] + 1); ctx.textBaseline = "alphabetic";
      }

      /* labels */
      const placed = [], hidden = [];
      for (const set of F.labelSets) {
        if (set.alpha < 0.02) continue;
        for (const l of set.placed) { placed.push(l); drawLabel(l, set.alpha * A * (l.id ? dimOf(l.id) : 1)); }
        hidden.push(...set.hidden);
      }
      ctx.globalAlpha = 1;
      out.labels = { placed, hidden };
      return out.labels;
    }
    function drawLabel(l, a) {
      if (a < 0.02) return;
      ctx.globalAlpha = Math.min(1, a); ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
      ctx.shadowColor = "rgba(2,4,10,.9)"; ctx.shadowBlur = 6;
      l.lines.forEach((ln, i) => { ctx.font = ln.font; ctx.fillStyle = ln.colour; ctx.fillText(ln.text, l.x + (l.w - ln.w) * l.alignF, l.y + ln.base); });
      ctx.shadowBlur = 0;
    }
    /** A label request: lines of [text, font, colour] measured into a box; the caller adds its anchor and candidates. */
    function labelBox(lines) {
      let w = 0, h = 0;
      const ls = lines.map(([text, font, colour, size]) => { const lw = measure(ctx, font, text); w = Math.max(w, lw); h += size * 1.2; return { text, font, colour, w: lw, base: h - size * 0.28 }; });
      return { w: Math.ceil(w), h: Math.ceil(h), lines: ls };
    }
    const fontsReady = document.fonts && document.fonts.load
      ? Promise.all([`500 16px ${SERIF}`, `600 16px ${SERIF}`, `italic 500 16px ${SERIF}`, '400 12px "IBM Plex Mono"'].map((f) => document.fonts.load(f).catch(() => null))).then(() => { widthCache.clear(); })
      : Promise.resolve();
    return { resize, draw, labelBox, out, fontsReady, fonts: { lf: (k) => `600 ${Math.round(14 + 2 * k)}px ${SERIF}`, sf: (k) => `italic 500 ${Math.round(13 + k)}px ${SERIF}`, size: { lf: (k) => Math.round(14 + 2 * k), sf: (k) => Math.round(13 + k) } },
      colours: { INK, MUTE, HOT, GOLD, NEUTRAL } };
  }

  /** One painted form on its own canvas of px device pixels, for the body page's sprites (Amendment 4: the graph's gold and gems). */
  function paintAlone(kind, reg, px) {
    const c = canvas2(px, px), g = c.getContext("2d"), R = px / 2 - 2;
    ({ medallion: paintMedallion(reg), joint: paintJoint(reg), gem: paintGem, diamond: paintDiamond })[kind](g, px / 2, px / 2, R);
    return c;
  }
  window.FreyjaScene = { create, makeSky, paintAlone, glowSprite, colours: { INK, MUTE, HOT, GOLD, NEUTRAL } };
})();
