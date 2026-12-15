// Full-episode painted 2.5D renderer. Reads an edit list (edit.json) of shots that
// reference the asset bank: locations (auto-split plates), cast and prop cutouts, Hex.
// Contract: window.setup(timeline, {edit}) / renderAt(T) / frameJPEG(q).
import * as THREE from 'three';

const W = 1080, H = 1920, ASP = W / H;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const FOV0 = 42, T0 = Math.tan(THREE.MathUtils.degToRad(FOV0 / 2));
const ZN = 4.6, ZF = 320;
const cam = new THREE.PerspectiveCamera(39.5, ASP, 0.05, 5000);
const BANK = './bank';

let TL = null; const U = { time: { value: 0 } };
const loader = new THREE.TextureLoader();
const texCache = {};
const tex = (url, srgb = false) => texCache[url + srgb] || (texCache[url + srgb] = new Promise((res, rej) => loader.load(url, t => {
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 8; res(t);
}, undefined, rej)));
const img = url => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
const zOf = d => 1 / (1 / ZF + Math.max(0, Math.min(1, d)) * (1 / ZN - 1 / ZF));
const world = (u, v, z) => new THREE.Vector3((2 * u - 1) * T0 * ASP * z, (2 * v - 1) * T0 * z, -z);
const hash = n => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
const noise1 = t => { const i = Math.floor(t), f = t - i, u = f * f * (3 - 2 * f); return (hash(i) * (1 - u) + hash(i + 1) * u) * 2 - 1; };

async function readDepth(url) {
  const im = await img(url);
  const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0);
  const p = x.getImageData(0, 0, im.width, im.height).data;
  const out = new Float32Array(im.width * im.height);
  for (let i = 0; i < out.length; i++) out[i] = (p[i * 4] * 256 + p[i * 4 + 1]) / 65535;
  return { w: im.width, h: im.height, d: out, at(u, v) {
    const x = Math.min(this.w - 1, Math.max(0, Math.round(u * (this.w - 1))));
    const y = Math.min(this.h - 1, Math.max(0, Math.round((1 - v) * (this.h - 1))));
    return this.d[y * this.w + x];
  } };
}

function paintMat(map, o) {
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: map }, time: U.time, water: { value: o.water ? 1 : 0 }, hz: { value: o.hz || 0.5 },
      bias: { value: o.bias || 0 }, dim: { value: o.dim == null ? 1 : o.dim }, tint: { value: new THREE.Color(o.tint || 0xffffff) } },
    transparent: true, depthTest: false, depthWrite: false,
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `uniform sampler2D map; uniform float time, water, hz, bias, dim; uniform vec3 tint; varying vec2 vUv;
      void main(){
        vec2 uv = vUv;
        vec4 c0 = texture2D(map, uv, bias);
        vec4 c = c0;
        if (water > 0.0) {
          float wet = clamp((hz - uv.y) * 6.0, 0.0, 1.0) * clamp((c0.b - c0.r) * 6.0 + 0.6, 0.0, 1.0);
          float near = clamp((hz - uv.y) * 2.5, 0.0, 1.0);
          uv.x += (sin(uv.y * 310.0 + time * 1.7) * 0.0011 + sin(uv.y * 95.0 - time * 0.8 + uv.x * 23.0) * 0.0009) * near * wet;
          uv.y += sin(uv.x * 37.0 + time * 1.1 + uv.y * 80.0) * 0.0007 * near * wet;
          c = texture2D(map, uv, bias);
          float warm = clamp((c.r - c.b) * 2.6, 0.0, 1.0) * clamp((hz - uv.y) * 8.0, 0.0, 1.0);
          float sh = 0.5 + 0.5 * sin(uv.x * 260.0 + time * 2.6 + sin(uv.y * 420.0 + time) * 2.5);
          c.rgb += c.rgb * warm * sh * 0.45; c.a = c0.a;
        }
        c.rgb *= dim * tint;
        gl_FragColor = c;
      }`,
  });
}

// ---------- locations ----------
const LOC = {};
async function loadLocation(id) {
  if (LOC[id]) return LOC[id];
  const dir = id.startsWith('./') || id.startsWith('../') ? id : `${BANK}/locations/${id}`;
  const meta = await (await fetch(`${dir}/layers.json`)).json();
  const full = await readDepth(`${dir}/depth_full.png`);
  const layers = [];
  for (let i = 0; i < meta.layers.length; i++) {
    const L = meta.layers[i];
    const [map, dm] = await Promise.all([tex(`${dir}/${L.file}`), readDepth(`${dir}/${L.depth}`)]);
    map.generateMipmaps = true; map.minFilter = THREE.LinearMipmapLinearFilter;
    const NX = 150, NY = 266;
    const geo = new THREE.PlaneGeometry(1, 1, NX, NY);
    const pos = geo.attributes.position, uv = geo.attributes.uv;
    const sky = meta.sky_d || 0;
    const isSky = L.kind ? L.kind === 'sky' : (i === 0 && L.range[1] <= 0.08);
    const relief = i === 0 ? 1 : 0.45, mid = (L.range[0] + L.range[1]) / 2;
    for (let k = 0; k < pos.count; k++) {
      const u = uv.getX(k), v = uv.getY(k);
      const raw = dm.at(u, v), dr = i === 0 ? raw : mid + (raw - mid) * relief;
      const d = (dr - sky) / (1 - sky);
      const z = isSky || (i === 0 && d < 0.015) ? ZF : zOf(d);
      const p = world(u, v, z); pos.setXYZ(k, p.x, p.y, p.z);
    }
    pos.needsUpdate = true;
    // border vertices, used to keep the layer's edges out of the frame whatever the camera does
    const edge = [], img = map.image, cv = document.createElement('canvas');
    cv.width = 192; cv.height = 340; const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, 192, 340);
    const A = cx.getImageData(0, 0, 192, 340).data;
    const painted = (u, v) => {        // any visible paint within ~3% of this border point?
      for (let dy = -6; dy <= 6; dy += 3) for (let dx = -6; dx <= 6; dx += 3) {
        const x = Math.min(191, Math.max(0, Math.round(u * 191) + dx)), y = Math.min(339, Math.max(0, Math.round((1 - v) * 339) + dy));
        if (A[(y * 192 + x) * 4 + 3] > 24) return true;
      }
      return false;
    };
    for (let k = 0; k < pos.count; k++) {
      const u = uv.getX(k), v = uv.getY(k), ix = Math.round(u * NX), iy = Math.round(v * NY);
      const side = u < 1e-4 ? 'l' : u > 1 - 1e-4 ? 'r' : v < 1e-4 ? 'b' : v > 1 - 1e-4 ? 't' : null;
      if (side && ((side === 'l' || side === 'r') ? iy % 19 === 0 : ix % 15 === 0) && painted(u, v)) edge.push([new THREE.Vector3(pos.getX(k), pos.getY(k), pos.getZ(k)), side]);
    }
    layers.push({ geo, map, edge, range: L.range, water: L.water != null ? L.water : (meta.water && i < meta.layers.length - 1 && !isSky) });
  }
  const nearZ = zOf(meta.layers[meta.layers.length - 1].range[0] + 0.15);
  return (LOC[id] = { id, meta, layers, full, nearZ });
}
// depth (z) and layer index at an image point
function placeAt(loc, px, py) {
  const u = px / loc.meta.w, v = 1 - py / loc.meta.h;
  const d = loc.full.at(u, v + 0.004);
  const sky = loc.meta.sky_d || 0;
  let li = 0; loc.layers.forEach((L, i) => { if (d >= L.range[0]) li = i; });
  return { u, v, z: zOf((d - sky) / (1 - sky)), layer: li };
}

// ---------- Hex ----------
const HEX = { tex: {} };
async function loadHex() {
  if (HEX.meta) return;
  HEX.meta = await (await fetch('./assets/hexp/rig.json')).json();
  await Promise.all(['body', 'head', 'tip', 'blink', 'wide', 'mouth1', 'mouth2'].map(async k => { HEX.tex[k] = await tex(`./assets/hexp/${k}.png`, true); }));
}
function makeHexRig(h, o = {}) {
  const { w: PW, h: PH, neck, tip } = HEX.meta;
  const w = h * PW / PH;
  const loc = (px, py) => new THREE.Vector2((px / PW - 0.5) * w, (0.5 - py / PH) * h);
  const geo = new THREE.PlaneGeometry(w, h);
  const grade = new THREE.Color(o.grade || 0xffffff);
  const plane = (k, z, order) => {
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: HEX.tex[k], color: grade, transparent: true, depthTest: false, depthWrite: false }));
    m.position.z = z; m.renderOrder = (o.order || 60) + order * 0.01; return m;
  };
  const g = new THREE.Group();
  const body = plane('body', 0, 1); g.add(body);
  const n = loc(neck[0], neck[1]), tp = loc(tip[0], tip[1]);
  const head = new THREE.Group(); head.position.set(n.x, n.y, 0.004 * h); g.add(head);
  const hp = (k, z, ord) => { const m = plane(k, z, ord); m.position.x = -n.x; m.position.y = -n.y; head.add(m); return m; };
  hp('head', 0, 2);
  const blink = hp('blink', 0.001 * h, 3), wide = hp('wide', 0.001 * h, 3), m1 = hp('mouth1', 0.0015 * h, 4), m2 = hp('mouth2', 0.0015 * h, 4);
  const tipG = new THREE.Group(); tipG.position.set(tp.x - n.x, tp.y - n.y, 0.002 * h); head.add(tipG);
  const tipM = plane('tip', 0, 5); tipM.position.x = -tp.x; tipM.position.y = -tp.y; tipG.add(tipM);
  if (o.pos) g.position.copy(o.pos);
  const base = g.position.clone();
  g.userData.update = (T, t) => {
    g.position.y = base.y + Math.sin(t * 2.1) * h * 0.003;
    body.scale.y = 1 + Math.sin(t * 2.1) * 0.006;
    const env = TL && TL.env ? (TL.env[Math.floor(T * 30)] || 0) : 0;
    const lvl = env > 0.42 ? 2 : env > 0.16 ? 1 : 0;
    head.rotation.z = Math.sin(t * 1.3) * 0.028 + (lvl ? Math.sin(t * 9) * 0.008 : 0);
    tipG.rotation.z = Math.sin(t * 2.2 + 1) * 0.07 + Math.sin(t * 5.3) * 0.014 + Math.sin(t * 0.7) * 0.03;
    const cyc = 3.4 + 1.6 * Math.abs(Math.sin(Math.floor(t / 4) * 12.9898) * 43758.5453 % 1);
    blink.visible = (t % cyc) < 0.13 && o.mood !== 'wide'; wide.visible = o.mood === 'wide';
    m1.visible = lvl === 1; m2.visible = lvl === 2;
  };
  return g;
}

function radialTex(stops, size = 256) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const x = c.getContext('2d'), g = x.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  stops.forEach(([o, col]) => g.addColorStop(o, col)); x.fillStyle = g; x.fillRect(0, 0, size, size);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
let SHADOW, VIG;

// a cutout (cast member or prop) standing on a point of the location, or floating as an insert
async function cutout(kind, id, h, o = {}) {
  const info = BANKIDX[kind][id];
  const t = await tex(`${BANK}/${info.file}`, true);
  const w = h * info.w / info.h;
  const geo = new THREE.PlaneGeometry(w, h); geo.translate(0, o.center ? 0 : h / 2, 0);   // origin at the feet unless centered
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: t, color: new THREE.Color(o.grade || 0xffffff), transparent: true, depthTest: false, depthWrite: false }));
  m.frustumCulled = false;
  return m;
}

// ---------- shots ----------
let BANKIDX, SHOTS = [];
async function buildShot(s) {
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x0b1c26);
  const loc = await loadLocation(s.loc);
  const hz = 1 - loc.meta.horizon / loc.meta.h;
  const insert = !!s.insert;
  loc.layers.forEach((L, i) => {
    const m = new THREE.Mesh(L.geo, paintMat(L.map, { water: L.water && !insert, hz, bias: insert ? 3.2 : 0, dim: insert ? 0.55 : 1, tint: s.tint }));
    m.renderOrder = i * 10; m.frustumCulled = false; scene.add(m);
  });
  const shot = { ...s, scene, loc, anims: [], nearZ: loc.nearZ };

  // mist
  if (s.fog) {
    const fog = await tex('./assets/plates/lighthouse/fog.png', true);
    const band = (z, v, hgt, op, speed, order, rep) => {
      const t = fog.clone(); t.wrapS = THREE.RepeatWrapping; t.repeat.set(rep, 1); t.needsUpdate = true;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * T0 * ASP * z * 2.4, hgt * 2 * T0 * z),
        new THREE.MeshBasicMaterial({ map: t, transparent: true, opacity: op * (s.fog === true ? 1 : s.fog), depthTest: false, depthWrite: false }));
      m.position.copy(world(0.5, v, z)); m.renderOrder = order; m.frustumCulled = false; scene.add(m);
      const off = (z * 0.137) % 1; shot.anims.push(tt => { t.offset.x = off + tt * speed; });
    };
    band(140, hz + 0.07, 0.16, 0.42, 0.006, 2, 1.4);
    band(55, hz + 0.035, 0.09, 0.5, -0.009, 3, 1.8);
    band(26, hz - 0.03, 0.05, 0.2, 0.014, 4, 2.2);
  }

  // cast members standing in the location
  for (const c of s.cast || []) {
    const p = placeAt(loc, c.x, c.y);
    const h = c.h * 2 * T0 * p.z;
    const m = await cutout('cast', c.id, h, { grade: c.grade || s.grade });
    const base = world(p.u, p.v, p.z); m.position.copy(base);
    m.renderOrder = p.layer * 10 + 5 + (c.order || 0);
    if (c.flip) m.scale.x = -1;
    scene.add(m);
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(h * 0.45, h * 0.05), new THREE.MeshBasicMaterial({ map: SHADOW, transparent: true, opacity: 0.8, depthTest: false, depthWrite: false }));
    sh.position.copy(base); sh.position.y += h * 0.005; sh.renderOrder = m.renderOrder - 0.5; scene.add(sh);
    const dx = (c.move || [0, 0])[0], dy = (c.move || [0, 0])[1];
    const end = world((c.x + dx) / loc.meta.w, 1 - (c.y + dy) / loc.meta.h, p.z);
    const ph = c.phase || 0, sx = c.flip ? -1 : 1;
    shot.anims.push(t => {
      const k = Math.min(1, t / (s.end - s.start));
      m.position.lerpVectors(base, end, k); sh.position.copy(m.position);
      if (c.anim === 'laugh') {
        m.position.y += Math.abs(Math.sin(t * 8 + ph)) * h * 0.012;
        m.rotation.z = Math.sin(t * 8 + ph) * 0.02; m.scale.set(sx, 1 + Math.abs(Math.sin(t * 8)) * 0.012, 1);
      } else if (c.anim === 'walk') {
        m.position.y += Math.abs(Math.sin(t * 6 + ph)) * h * 0.02; m.rotation.z = Math.sin(t * 6 + ph) * 0.03;
      } else {
        m.scale.set(sx, 1 + Math.sin(t * 2 + ph) * 0.008, 1); m.rotation.z = Math.sin(t * 1.1 + ph) * 0.012;
      }
    });
  }

  // a prop: placed on a surface (x,y in the painting) or as a floating insert in front
  if (s.prop) {
    const p = s.prop;
    if (p.x != null) {
      const q = placeAt(loc, p.x, p.y);
      const m = await cutout('props', p.id, p.h * 2 * T0 * q.z, { grade: s.grade });
      if (p.flip) m.scale.x = -1;
      const base = world(q.u, q.v, q.z); m.position.copy(base); m.renderOrder = q.layer * 10 + 6; scene.add(m);
      const mv = p.move || [0, 0], dur = s.end - s.start, fh = 2 * T0 * q.z;
      if (p.anim === 'drift' || p.anim === 'jitter' || mv[0] || mv[1]) shot.anims.push(t => {
        const e = Math.min(1, t / dur);      // steady glide (a ship does not ease in and out)
        const end = world((p.x + mv[0]) / loc.meta.w, 1 - (p.y + mv[1]) / loc.meta.h, q.z);
        m.position.lerpVectors(base, end, e); m.rotation.z = 0;
        if (p.anim === 'drift') { m.position.y += Math.sin(t * 0.9) * 0.002 * fh; m.rotation.z = Math.sin(t * 0.7) * 0.006; }
        if (p.anim === 'jitter') { const a = e * e * 0.01 * fh; m.position.x += noise1(t * 40) * a; m.position.y += noise1(t * 43 + 7) * a; }
      });
    } else {
      const z = 2.6, fh = 2 * T0 * z;
      const m = await cutout('props', p.id, p.size * fh, { center: true, grade: p.grade || s.grade });
      const base = new THREE.Vector3(((p.sx ?? 0.5) - 0.5) * fh * ASP, (0.5 - (p.sy ?? 0.5)) * fh, -z);
      m.position.copy(base); m.renderOrder = 80; scene.add(m);
      shot.nearZ = z * 1.6;
      const dur = s.end - s.start;
      shot.anims.push(t => {
        m.position.copy(base); m.rotation.set(0, 0, 0);
        if (p.anim === 'jitter') {            // vibration that builds up
          const a = Math.min(1, t / dur) ** 2 * 0.012 * fh;
          m.position.x += noise1(t * 40) * a; m.position.y += noise1(t * 43 + 7) * a; m.rotation.z = noise1(t * 37 + 3) * 0.02 * Math.min(1, t / dur);
        } else if (p.anim === 'fall') {       // slides, tips over and drops out of frame
          const f = Math.max(0, t - 0.5);
          m.position.y -= 0.5 * 9 * f * f * 0.35; m.position.x += f * 0.25; m.rotation.z = -f * 1.4;
        } else if (p.anim === 'swing') {      // a bell or lantern swinging, struck again and again
          const k = t % 1.1; m.rotation.z = Math.sin(k * 9) * 0.28 * Math.exp(-k * 2.2);
          m.position.x += noise1(t * 30) * 0.004 * fh * Math.exp(-k * 4);
        } else {                               // gentle float
          m.position.y += Math.sin(t * 1.6) * 0.006 * fh; m.rotation.z = Math.sin(t * 1.1) * 0.03;
        }
      });
    }
  }

  // Hex
  if (s.hex) {
    await loadHex();
    // no flat edge to sit on (e.g. a rough log): stand him on the ground, low and a little left of centre,
    // rather than leaving him out (QA C7, ep 006)
    const seat = s.hex.seat || (loc.meta.seat && [loc.meta.seat.x, loc.meta.seat.y]) || [loc.meta.w * 0.45, loc.meta.h * 0.8];
    if (!loc.meta.seat && !s.hex.seat) console.warn(`shot ${s.cue}: scene has no seat for Hex, standing him on the ground`);
    if (seat) {
      let q = placeAt(loc, seat[0], seat[1] + loc.meta.h * 0.012);
      if (!loc.meta.seat && !s.hex.seat) {
        // standing on the ground (C7 fallback): his feet point can fall on a far layer in an outdoor scene,
        // which drew him behind the ground with only his head showing (QA C10, eps 006, 009). Take the depth
        // and layer of the ground just below him instead, so he stands in front of it.
        const g = placeAt(loc, seat[0], Math.min(loc.meta.h * 0.985, seat[1] + loc.meta.h * 0.1));
        if (g.layer > q.layer) q = { ...q, z: g.z, layer: g.layer };
      }
      const z = q.z - 0.05, h = (s.hex.size || 0.27) * 2 * T0 * z, pad = 24 / 1216;
      const p = world(q.u, q.v, z);
      const rig = makeHexRig(h, { pos: new THREE.Vector3(p.x, p.y + h / 2 - h * pad - h * 0.012, p.z), grade: s.hex.grade || s.grade || 0xbcc4dc, mood: s.hex.mood, order: q.layer * 10 + 7 });
      scene.add(rig);
      const sh = new THREE.Mesh(new THREE.PlaneGeometry(h * 0.62, h * 0.07), new THREE.MeshBasicMaterial({ map: SHADOW, transparent: true, depthTest: false, depthWrite: false }));
      sh.position.set(p.x + h * 0.03, p.y + h * 0.005, p.z + 0.01); sh.renderOrder = q.layer * 10 + 6.5; scene.add(sh);
      shot.anims.push((t, T) => rig.userData.update(T, t));
    }
  }
  return shot;
}

// camera moves, scaled to the nearest depth so the foreground never over-stretches
const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const MOVES = {
  push: (e, z) => [[-0.01 * z + 0.03 * z * e, 0.005 * z * e, -0.14 * z * e], 0.35],
  pushFast: (e, z) => [[0, 0.004 * z * e, -0.2 * z * e], 0.35],
  pull: (e, z) => [[0.02 * z - 0.03 * z * e, 0.004 * z * (1 - e), -0.14 * z * (1 - e)], 0.35],
  panL: (e, z) => [[0.04 * z - 0.08 * z * e, 0, -0.06 * z], 0.15],
  panR: (e, z) => [[-0.04 * z + 0.08 * z * e, 0, -0.06 * z], 0.15],
  rise: (e, z) => [[0, -0.035 * z + 0.07 * z * e, -0.08 * z], 0.3],
  drop: (e, z) => [[0, 0.035 * z - 0.07 * z * e, -0.08 * z], 0.3],
  hold: (e, z) => [[0, 0, -0.04 * z * e], 0.3],
};

async function build(edit) {
  BANKIDX = await (await fetch(`${BANK}/index.json`)).json();
  SHADOW = radialTex([[0, 'rgba(0,0,0,0.75)'], [0.6, 'rgba(0,0,0,0.3)'], [1, 'rgba(0,0,0,0)']]);
  for (const s of edit.shots) SHOTS.push(await buildShot(s));
  const vh = 2 * Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) * 1.03;
  VIG = new THREE.Mesh(new THREE.PlaneGeometry(vh * ASP, vh), new THREE.MeshBasicMaterial({
    map: radialTex([[0, 'rgba(0,0,0,0)'], [0.55, 'rgba(0,0,0,0)'], [1, 'rgba(4,10,18,0.6)']], 512), transparent: true, depthTest: false, depthWrite: false }));
  VIG.position.z = -1; VIG.renderOrder = 999; VIG.frustumCulled = false; cam.add(VIG);
}

const _v = new THREE.Vector3();
function placeCam(s, T, t, dur) {
  const e = ease(Math.min(1, Math.max(0, t / dur)));
  const z = s.nearZ * (s.moveScale || 1);
  const [p, look] = (MOVES[s.move] || MOVES.push)(e, z);
  let sx = 0, sy = 0, sr = 0;
  if (s.shake) {
    const a = s.shake * (s.shakeRamp ? Math.min(1, t / dur * 1.6) : 1);
    sx = noise1(T * 18) * a * 0.012 * z; sy = noise1(T * 21 + 5) * a * 0.012 * z; sr = noise1(T * 15 + 9) * a * 0.012;
  }
  cam.position.set(p[0] + sx + Math.sin(T * 0.9) * 0.0009 * z, p[1] + sy + Math.sin(T * 1.3) * 0.0007 * z, p[2]);
  cam.lookAt(cam.position.x * look, cam.position.y * look, -100);
  cam.rotation.z += sr;
}
function safeCrop(s) {
  if (s.safe) return s.safe;
  const dur = s.end - s.start; let k = 1;
  if (!s.insert && s.loc && s.loc.layers) {
    cam.clearViewOffset(); cam.updateProjectionMatrix();
    for (let i = 0; i <= 24; i++) {
      const t = dur * i / 24; placeCam(s, s.start + t, t, dur); cam.updateMatrixWorld();
      for (const L of s.loc.layers) for (const [p, side] of L.edge) {
        _v.copy(p).project(cam);
        if (_v.z > 1) continue;                       // behind the camera
        const c = side === 'l' ? -_v.x : side === 'r' ? _v.x : side === 'b' ? -_v.y : _v.y;   // >= 1 means outside the frame
        if (c > 0.05 && c < 1) k = Math.max(k, 1 / c);
      }
    }
  }
  return (s.safe = Math.min(1.35, k * 1.01));
}
function renderAt(T) {
  U.time.value = T;
  let s = SHOTS.find(x => T >= x.start && T < x.end) || SHOTS[SHOTS.length - 1];
  const t = T - s.start, dur = s.end - s.start;
  const k = safeCrop(s);
  placeCam(s, T, t, dur);
  // framing: a centred safety crop (k) so no layer edge shows, then an optional close-up inside it
  const zoom = s.zoom || 1;
  if (zoom > 1 || k > 1) {
    const bw = W / k, bh = H / k, bx = (W - bw) / 2, by = (H - bh) / 2;
    const fw = bw / zoom, fh = bh / zoom, f = s.focus || [0.5, 0.5];
    cam.setViewOffset(W, H, bx + Math.min(bw - fw, Math.max(0, f[0] * bw - fw / 2)), by + Math.min(bh - fh, Math.max(0, f[1] * bh - fh / 2)), fw, fh);
  } else cam.clearViewOffset();
  cam.updateMatrixWorld();
  s.anims.forEach(a => a(t, T));
  if (!s.scene.children.includes(cam)) s.scene.add(cam);
  renderer.render(s.scene, cam);
}

window.setup = async (tl, o) => { TL = tl; await build(o.edit); renderAt(0); return true; };
window.renderAt = renderAt;
window.frameJPEG = q => renderer.domElement.toDataURL('image/jpeg', q);
window.ready = true;
