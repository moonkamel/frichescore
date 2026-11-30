// Scène 3D de la page d'accueil : un territoire en relief, chaque friche est une colonne lumineuse dont la hauteur
// est son score. Données fictives (illustration). Chargée après l'affichage, désactivée si WebGL est absent ;
// image fixe si l'utilisateur a demandé moins d'animations.
import * as THREE from "/site/vendor/three.module.min.js";

const canvas = document.getElementById("hero-canvas");
const hero = document.getElementById("hero");
const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function supportsWebGL() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; }
}

async function vitrine() {
  // vraies friches (base commune, données publiques) si le serveur en a ; sinon, territoire fictif
  try {
    const ctl = new AbortController(); const tm = setTimeout(() => ctl.abort(), 3000);
    const r = await fetch("/api/vitrine", { signal: ctl.signal }); clearTimeout(tm);
    if (!r.ok) return null;
    const d = await r.json();
    return d && d.reel ? d : null;
  } catch (e) { return null; }
}
if (canvas && supportsWebGL()) vitrine().then(init);

function esc(v) { return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

function relief(x, z) {
  return 0.55 * Math.sin(x * 0.18) * Math.cos(z * 0.21) + 0.35 * Math.sin(x * 0.07 + z * 0.11) + 0.18 * Math.cos(x * 0.43 - z * 0.37);
}

function init(real) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x08141a, 34, 86);
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 200);

  // --- terrain : grille lumineuse calculée dans le shader (pas de géométrie filaire coûteuse)
  const W = 120, D = 90;
  const geo = new THREE.PlaneGeometry(W, D, 180, 135);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) pos.setY(i, relief(pos.getX(i), pos.getZ(i)));
  geo.computeVertexNormals();
  const ground = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    transparent: true,
    uniforms: { uTime: { value: 0 }, uFogColor: { value: new THREE.Color(0x08141a) } },
    vertexShader: `varying vec3 vP; varying float vD; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vP=w.xyz; vec4 mv=viewMatrix*w; vD=-mv.z; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform float uTime; uniform vec3 uFogColor; varying vec3 vP; varying float vD;
      float line(float c, float w){ float f=abs(fract(c-0.5)-0.5)/fwidth(c); return 1.0-min(f/w,1.0); }
      void main(){
        float g = max(line(vP.x*0.5,1.0), line(vP.z*0.5,1.0));
        float g2 = max(line(vP.x*0.1,1.4), line(vP.z*0.1,1.4));
        float h = smoothstep(-0.8,0.9,vP.y);
        vec3 base = mix(vec3(0.03,0.08,0.09), vec3(0.05,0.15,0.14), h);
        float scan = smoothstep(0.0,0.6,1.0-abs(fract((vP.z+vP.x*0.3)*0.04-uTime*0.05)-0.5)*8.0)*0.25;
        vec3 col = base + vec3(0.12,0.62,0.48)*(g*0.18+g2*0.30+scan*g*0.6);
        float fog = smoothstep(30.0,80.0,vD);
        gl_FragColor = vec4(mix(col,uFogColor,fog), 1.0-fog);
      }`,
    extensions: { derivatives: true },
  }));
  scene.add(ground);

  // --- friches : colonnes instanciées
  const r = rng(42);
  let N = 150;
  const sites = [];
  if (real) {
    // projection des coordonnées réelles dans l'emprise de la scène (~46 × 32 unités)
    const lons = real.friches.map((f) => f.lon), lats = real.friches.map((f) => f.lat);
    const lat0 = (Math.min(...lats) + Math.max(...lats)) / 2, lon0 = (Math.min(...lons) + Math.max(...lons)) / 2;
    const kx = Math.cos(lat0 * Math.PI / 180);
    const sx = Math.max(0.01, (Math.max(...lons) - Math.min(...lons)) * kx), sz = Math.max(0.01, Math.max(...lats) - Math.min(...lats));
    const K = Math.min(46 / sx, 32 / sz);
    real.friches.forEach((f) => {
      const x = (f.lon - lon0) * kx * K, z = -(f.lat - lat0) * K;
      sites.push({ x, z, y: relief(x, z), score: f.score, f });
    });
    N = sites.length;
    const a = document.querySelector("#hud-a .card"), b = document.querySelector("#hud-b .card"), note = document.querySelector(".hero-note");
    const best = real.friches[0];
    if (a && best) a.innerHTML = `<div class="t">${esc(best.nom || "Friche")}</div><div style="display:flex;align-items:baseline;gap:8px;margin-top:4px"><span class="score">${Math.round(best.score)}</span><span>/ 100 · ${esc((best.usage || "").toLowerCase())} · ${esc(best.commune || "")}</span></div>`;
    if (b) { if (real.signal) b.innerHTML = `<div class="t"><span class="dot"></span>Signal d'opportunité</div><div style="margin-top:4px">${esc(real.signal.titre)}</div>`; else b.parentElement.remove(); }
    if (note) note.textContent = `Données réelles : ${real.n} friches Cartofriches — ${real.territoire} · hauteur = FricheScore`;
  } else for (let i = 0; i < N; i++) {
    // agglomérations : les friches se concentrent autour de quelques pôles
    const pole = [[-14, -6], [6, -10], [16, 6], [-4, 8], [-22, 10]][Math.floor(r() * 5)];
    const a = r() * Math.PI * 2, d = Math.pow(r(), 0.7) * 9;
    const x = pole[0] + Math.cos(a) * d, z = pole[1] + Math.sin(a) * d * 0.8;
    const score = Math.round(25 + Math.pow(r(), 0.85) * 72);
    sites.push({ x, z, y: relief(x, z), score });
  }
  sites.sort((p, q) => q.score - p.score);
  const box = new THREE.BoxGeometry(0.34, 1, 0.34);
  box.translate(0, 0.5, 0);
  const mat = new THREE.MeshBasicMaterial({ vertexColors: false, transparent: true, opacity: 0.92 });
  const cols = new THREE.InstancedMesh(box, mat, N);
  const low = new THREE.Color(0xe8a33a), mid = new THREE.Color(0x3aa6a0), high = new THREE.Color(0x3fe0a8);
  const tmp = new THREE.Color();
  sites.forEach((s, i) => {
    const t = (s.score - 25) / 72;
    tmp.copy(t < 0.5 ? low.clone().lerp(mid, t * 2) : mid.clone().lerp(high, (t - 0.5) * 2));
    cols.setColorAt(i, tmp);
    s.h = 0.3 + Math.pow(t, 1.7) * 4.6;
    s.delay = Math.hypot(s.x, s.z) * 0.035 + r() * 0.25;
  });
  scene.add(cols);

  // halos au sommet des 12 meilleures friches
  const top = sites.slice(0, 12);
  const glowTex = (() => {
    const c = document.createElement("canvas"); c.width = c.height = 64;
    const g = c.getContext("2d"), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, "rgba(140,255,210,1)"); grd.addColorStop(0.3, "rgba(63,224,168,.55)"); grd.addColorStop(1, "rgba(63,224,168,0)");
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
  })();
  const glowGeo = new THREE.BufferGeometry();
  glowGeo.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(top.length * 3), 3));
  const glows = new THREE.Points(glowGeo, new THREE.PointsMaterial({ size: 1.8, map: glowTex, transparent: true, depthWrite: false,
    blending: THREE.AdditiveBlending, sizeAttenuation: true }));
  scene.add(glows);

  // anneaux de pulsation sous les 3 premières
  const rings = top.slice(0, 3).map((s) => {
    const m = new THREE.Mesh(new THREE.RingGeometry(0.5, 0.62, 48), new THREE.MeshBasicMaterial({ color: 0x3fe0a8, transparent: true,
      opacity: 0.6, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
    m.rotation.x = -Math.PI / 2; m.position.set(s.x, s.y + 0.05, s.z); scene.add(m); return m;
  });

  // un signal d'opportunité (anneau ambre) sur une friche moyenne
  const sigReal = real && real.signal ? sites.find((s) => Math.abs(s.f.lon - real.signal.lon) < 1e-4 && Math.abs(s.f.lat - real.signal.lat) < 1e-4) : null;
  const sig = real ? (sigReal || sites[0]) : sites[Math.floor(N * 0.35)];
  const sigRing = new THREE.Mesh(new THREE.RingGeometry(0.55, 0.7, 48), new THREE.MeshBasicMaterial({ color: 0xf2b134, transparent: true,
    opacity: 0.7, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
  sigRing.rotation.x = -Math.PI / 2; sigRing.position.set(sig.x, sig.y + 0.05, sig.z); sigRing.visible = !real || !!sigReal; scene.add(sigRing);

  // --- étiquettes HTML accrochées à deux colonnes
  // choisies une fois la scène posée : une friche du haut du classement et le signal, dans la moitié droite
  const anchors = [
    { el: document.getElementById("hud-a"), pool: real ? sites.slice(0, 12) : sites.slice(0, 25), s: null },
    { el: document.getElementById("hud-b"), pool: real ? (real.signal ? sites.filter((s) => Math.abs(s.f.lon - real.signal.lon) < 1e-4 && Math.abs(s.f.lat - real.signal.lat) < 1e-4).slice(0, 1) : []) : [sig, ...sites.slice(30, 80)], s: null },
  ];
  let picked = false;

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), p3 = new THREE.Vector3(), v = new THREE.Vector3();
  let t0 = performance.now(), visible = true, mouseX = 0, mouseY = 0, scrollP = 0;

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = w < 700 ? 55 : 42;
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  window.addEventListener("pointermove", (e) => { mouseX = e.clientX / window.innerWidth - 0.5; mouseY = e.clientY / window.innerHeight - 0.5; }, { passive: true });
  window.addEventListener("scroll", () => { scrollP = Math.min(1, window.scrollY / (hero.offsetHeight || 1)); }, { passive: true });
  new IntersectionObserver((e) => { visible = e[0].isIntersecting; if (visible && !reduce) loop(); }).observe(hero);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && visible && !reduce) loop(); });

  const ease = (x) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
  let raf = 0;
  function frame(now) {
    const t = reduce ? 20 : (now - t0) / 1000;
    // croissance des colonnes au chargement
    sites.forEach((s, i) => {
      const k = ease((t - 0.2 - s.delay) / 1.1);
      sc.set(1, Math.max(0.001, s.h * k), 1);
      p3.set(s.x, s.y, s.z);
      m4.compose(p3, q, sc);
      cols.setMatrixAt(i, m4);
    });
    cols.instanceMatrix.needsUpdate = true;
    const gp = glowGeo.attributes.position;
    top.forEach((s, i) => { const k = ease((t - 0.2 - s.delay) / 1.1); gp.setXYZ(i, s.x, s.y + s.h * k + 0.15, s.z); });
    gp.needsUpdate = true;
    glows.material.size = 1.6 + Math.sin(t * 2.2) * 0.25;
    rings.forEach((m, i) => { const ph = (t * 0.6 + i * 0.33) % 1; m.scale.setScalar(1 + ph * 3.2); m.material.opacity = 0.65 * (1 - ph); });
    const sa = anchors[1].s || sig; sigRing.position.set(sa.x, sa.y + 0.05, sa.z);
    const ps = (t * 0.9) % 1; sigRing.scale.setScalar(1 + ps * 4); sigRing.material.opacity = 0.8 * (1 - ps);
    ground.material.uniforms.uTime.value = t;

    // caméra : lente orbite + parallaxe souris + plongée au défilement
    const narrow = canvas.clientWidth < 700;
    const ang = -0.5 + Math.sin(t * 0.05) * 0.22 + mouseX * 0.22;
    const radius = (narrow ? 50 : 44) - scrollP * 10, height = (narrow ? 30 : 23) - scrollP * 7 + mouseY * 2.5;
    // le territoire est décalé à droite sur grand écran pour laisser le texte lisible
    const off = narrow ? 0 : -18;
    camera.position.set(Math.sin(ang) * radius + off * Math.cos(ang), height, Math.cos(ang) * radius - off * Math.sin(ang));
    camera.lookAt(off * Math.cos(ang), 0.5 - scrollP * 1.5, -off * Math.sin(ang));
    renderer.render(scene, camera);

    // étiquettes
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const proj = (s) => { v.set(s.x, s.y + s.h * ease((t - 0.2 - s.delay) / 1.1) + 0.3, s.z).project(camera); return [(v.x * 0.5 + 0.5) * w, (-v.y * 0.5 + 0.5) * h, v.z]; };
    if (!picked && t > 1.5) {
      picked = true;
      const used = [];
      anchors.forEach((a) => {
        a.s = a.pool.find((s) => { const [x, y] = proj(s); return (real ? x > w * 0.52 && x < w * 0.95 : x > w * 0.6 && x < w * 0.9) && y > h * 0.2 && y < h * 0.8
          && used.every(([ux, uy]) => Math.hypot(ux - x, uy - y) > 230); }) || null;
        if (a.s) used.push(proj(a.s));
        if (a.s && real && a.el && a.el.id === "hud-a") {  // étiquette = la friche réellement désignée
          const f = a.s.f, rk = real.friches.indexOf(f) + 1, card = a.el.querySelector(".card");
          card.innerHTML = `<div class="t">${esc(f.nom || "Friche")} · n° ${rk}</div><div style="display:flex;align-items:baseline;gap:8px;margin-top:4px"><span class="score">${Math.round(f.score)}</span><span>/ 100 · ${esc((f.usage || "").toLowerCase())} · ${esc(f.commune || "")}</span></div>`;
        }
      });
    }
    anchors.forEach(({ el, s }) => {
      if (!el || !s) return;
      const [x, y, z] = proj(s);
      const show = z < 1 && x > w * 0.5 && x < w - 60 && y > 110 && y < h - 40 && t > 1.6;
      el.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      el.classList.toggle("on", show);
    });
  }
  function loop() {
    cancelAnimationFrame(raf);
    const step = (now) => { if (!visible || document.hidden) return; frame(now); raf = requestAnimationFrame(step); };
    raf = requestAnimationFrame(step);
  }
  document.documentElement.classList.add("has-3d");
  if (reduce) frame(0); else loop();
}
