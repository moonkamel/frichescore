// Vue 3D du territoire : les friches réelles du périmètre en colonnes (hauteur = FricheScore, emprise = surface,
// couleur = score), sur les contours départementaux. Survol : détail ; clic : fiche ; glisser : tourner ;
// molette : zoom ; clic droit ou Maj + glisser : déplacer.
import * as THREE from "/site/vendor/three.module.min.js";

const COL_LOW = new THREE.Color(0xe8a33a), COL_MID = new THREE.Color(0x2fa58f), COL_HIGH = new THREE.Color(0x3fe0a8);

export function supported() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; }
}

export function mount(el, { rows, depts, onOpen, onHover }) {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pts = rows.filter((r) => r.site.lat != null && r.site.lon != null);
  const canvas = document.createElement("canvas");
  canvas.className = "v3d-canvas";
  canvas.setAttribute("aria-label", "Vue 3D des friches du périmètre");
  el.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
  renderer.setClearColor(0x08141a);
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(0x08141a, 90, 220);
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 600);

  // --- projection locale (équirectangulaire corrigée de la latitude), mise à l'échelle sur ~70 unités
  const lats = pts.map((r) => r.site.lat), lons = pts.map((r) => r.site.lon);
  const lat0 = (Math.min(...lats) + Math.max(...lats)) / 2, lon0 = (Math.min(...lons) + Math.max(...lons)) / 2;
  const kx = Math.cos(lat0 * Math.PI / 180);
  const spanX = Math.max(0.02, (Math.max(...lons) - Math.min(...lons)) * kx), spanZ = Math.max(0.02, Math.max(...lats) - Math.min(...lats));
  const K = 70 / Math.max(spanX, spanZ);
  const P = (lon, lat) => [(lon - lon0) * kx * K, -(lat - lat0) * K];
  const kmPerUnit = 111 / K;

  // --- sol : grille lumineuse
  const groundSize = 400;
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(groundSize, groundSize, 1, 1), new THREE.ShaderMaterial({
    uniforms: { uFog: { value: new THREE.Color(0x08141a) }, uStep: { value: Math.max(1, 1 / kmPerUnit) } },
    vertexShader: "varying vec3 vP; varying float vD; void main(){ vec4 w=modelMatrix*vec4(position,1.0); vP=w.xyz; vec4 mv=viewMatrix*w; vD=-mv.z; gl_Position=projectionMatrix*mv; }",
    fragmentShader: `uniform vec3 uFog; uniform float uStep; varying vec3 vP; varying float vD;
      float line(float c){ float f=abs(fract(c-0.5)-0.5)/fwidth(c); return 1.0-min(f,1.0); }
      void main(){ float g=max(line(vP.x/uStep),line(vP.z/uStep)); float G=max(line(vP.x/(uStep*10.0)),line(vP.z/(uStep*10.0)));
        vec3 c=vec3(0.035,0.085,0.1)+vec3(0.12,0.62,0.48)*(g*0.07+G*0.16);
        gl_FragColor=vec4(mix(c,uFog,smoothstep(90.0,220.0,vD)),1.0); }`,
  }));
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);

  // --- contours départementaux proches
  const minLon = Math.min(...lons) - 1.5, maxLon = Math.max(...lons) + 1.5, minLat = Math.min(...lats) - 1, maxLat = Math.max(...lats) + 1;
  const lineMat = new THREE.LineBasicMaterial({ color: 0x3fe0a8, transparent: true, opacity: 0.35 });
  (depts || []).forEach((d) => (d.rings || []).forEach((ring) => {
    if (!ring.some(([lo, la]) => lo > minLon && lo < maxLon && la > minLat && la < maxLat)) return;
    const g = new THREE.BufferGeometry().setFromPoints(ring.map(([lo, la]) => { const [x, z] = P(lo, la); return new THREE.Vector3(x, 0.03, z); }));
    scene.add(new THREE.LineLoop(g, lineMat));
  }));

  // --- colonnes
  const N = pts.length;
  const box = new THREE.BoxGeometry(1, 1, 1);
  box.translate(0, 0.5, 0);
  const mesh = new THREE.InstancedMesh(box, new THREE.MeshLambertMaterial({ vertexColors: false }), N);
  scene.add(new THREE.AmbientLight(0xffffff, 1.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.4); sun.position.set(30, 60, 20); scene.add(sun);
  const H = 16;
  const tmpC = new THREE.Color(), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(), p3 = new THREE.Vector3();
  const items = pts.map((r, i) => {
    const [x, z] = P(r.site.lon, r.site.lat);
    const s = r.g.global;
    const t = Math.max(0, Math.min(1, (s - 40) / 45));
    const ha = Math.max(0.01, (r.site.surface_m2 || 5000) / 10000);
    const w = Math.max(0.3, Math.min(1.6, Math.sqrt(ha) * 0.35));  // emprise exagérée mais proportionnelle à la surface
    tmpC.copy(t < 0.5 ? COL_LOW.clone().lerp(COL_MID, t * 2) : COL_MID.clone().lerp(COL_HIGH, (t - 0.5) * 2));
    if (r.g.bloque) tmpC.set(0x6b4a4a);
    mesh.setColorAt(i, tmpC);
    return { r, x, z, w, h: 0.4 + Math.pow(t, 1.5) * H, delay: Math.hypot(x, z) * 0.008 + (i % 7) * 0.02 };
  });
  scene.add(mesh);

  // halos des 10 premières
  const top = items.slice().sort((a, b) => b.r.g.global - a.r.g.global).slice(0, 10);
  const glowTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d"), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, "rgba(160,255,220,1)"); grd.addColorStop(0.35, "rgba(63,224,168,.5)"); grd.addColorStop(1, "rgba(63,224,168,0)"); g.fillStyle = grd; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const glowGeo = new THREE.BufferGeometry(); glowGeo.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(top.length * 3), 3));
  const glows = new THREE.Points(glowGeo, new THREE.PointsMaterial({ size: 4, map: glowTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
  scene.add(glows);
  const ringMat = () => new THREE.MeshBasicMaterial({ color: 0x3fe0a8, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending });
  const rings = top.slice(0, 3).map((it) => { const m = new THREE.Mesh(new THREE.RingGeometry(1, 1.15, 48), ringMat()); m.rotation.x = -Math.PI / 2; m.position.set(it.x, 0.06, it.z); scene.add(m); return m; });

  // étiquettes de rang (top 5)
  const labels = top.slice(0, 5).map((it, k) => { const d = document.createElement("div"); d.className = "v3d-rank"; d.textContent = k + 1; el.appendChild(d); return { d, it }; });
  const tip = document.createElement("div"); tip.className = "v3d-tip"; tip.hidden = true; el.appendChild(tip);

  // --- caméra orbitale maison
  const target = new THREE.Vector3(0, 0, 0), goal = { target: target.clone(), radius: 95, theta: -0.6, phi: 0.95 };
  const cam = { radius: 140, theta: -0.9, phi: 1.1 };
  let auto = !reduce, drag = null, t0 = performance.now();
  function place() {
    cam.radius += (goal.radius - cam.radius) * 0.08; cam.theta += (goal.theta - cam.theta) * 0.08; cam.phi += (goal.phi - cam.phi) * 0.08;
    target.lerp(goal.target, 0.08);
    camera.position.set(target.x + cam.radius * Math.sin(cam.phi) * Math.sin(cam.theta), target.y + cam.radius * Math.cos(cam.phi), target.z + cam.radius * Math.sin(cam.phi) * Math.cos(cam.theta));
    camera.lookAt(target);
  }
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, pan: e.button === 2 || e.shiftKey, moved: 0 }; canvas.setPointerCapture(e.pointerId); auto = false; });
  canvas.addEventListener("pointerup", (e) => { if (drag && drag.moved < 5) pick(e, true); drag = null; });
  canvas.addEventListener("pointermove", (e) => {
    if (!drag) { pick(e, false); return; }
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.moved += Math.abs(dx) + Math.abs(dy);
    if (drag.pan) {
      const s = goal.radius / 600, right = new THREE.Vector3(Math.cos(cam.theta), 0, -Math.sin(cam.theta)), fwd = new THREE.Vector3(Math.sin(cam.theta), 0, Math.cos(cam.theta));
      goal.target.addScaledVector(right, -dx * s).addScaledVector(fwd, -dy * s);
    } else { goal.theta -= dx * 0.006; goal.phi = Math.max(0.25, Math.min(1.45, goal.phi - dy * 0.005)); }
  });
  canvas.addEventListener("wheel", (e) => { e.preventDefault(); auto = false; goal.radius = Math.max(12, Math.min(260, goal.radius * (1 + Math.sign(e.deltaY) * 0.12))); }, { passive: false });
  canvas.tabIndex = 0;
  canvas.addEventListener("keydown", (e) => {
    const k = { ArrowLeft: () => (goal.theta += 0.15), ArrowRight: () => (goal.theta -= 0.15), ArrowUp: () => (goal.radius *= 0.88), ArrowDown: () => (goal.radius *= 1.12) }[e.key];
    if (k) { e.preventDefault(); auto = false; k(); }
  });

  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  let hovered = -1;
  function pick(e, open) {
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObject(mesh)[0];
    const id = hit ? hit.instanceId : -1;
    if (open && id >= 0) { onOpen(items[id].r); return; }
    if (id !== hovered) { hovered = id; canvas.style.cursor = id >= 0 ? "pointer" : "grab"; }
    if (id >= 0) {
      const it = items[id], g = it.r.g;
      tip.innerHTML = onHover(it.r);
      tip.hidden = false;
      tip.style.transform = `translate(${e.clientX - r.left + 14}px, ${e.clientY - r.top + 14}px)`;
    } else tip.hidden = true;
  }

  function flyTo(row) {
    const it = items.find((x) => x.r === row || x.r.site.id === row.site.id); if (!it) return;
    auto = false; goal.target.set(it.x, 0, it.z); goal.radius = 28; goal.phi = 0.9;
  }
  function reset() { goal.target.set(0, 0, 0); goal.radius = 95; goal.phi = 0.95; goal.theta = -0.6; auto = !reduce; }

  function resize() {
    const w = el.clientWidth, h = el.clientHeight;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize); ro.observe(el); resize();

  const ease = (x) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
  let raf = 0, alive = true;
  const v = new THREE.Vector3();
  function frame(now) {
    if (!alive) return;
    if (!el.isConnected) { destroy(); return; }
    const t = reduce ? 10 : (now - t0) / 1000;
    if (auto) goal.theta -= 0.0012;
    items.forEach((it, i) => { const k = ease((t - 0.15 - it.delay) / 1.0); sc.set(it.w, Math.max(0.001, it.h * k), it.w); p3.set(it.x, 0, it.z); m4.compose(p3, q, sc); mesh.setMatrixAt(i, m4); });
    mesh.instanceMatrix.needsUpdate = true;
    const gp = glowGeo.attributes.position;
    top.forEach((it, i) => { gp.setXYZ(i, it.x, it.h * ease((t - 0.15 - it.delay) / 1.0) + 0.6, it.z); }); gp.needsUpdate = true;
    rings.forEach((m, i) => { const ph = (t * 0.5 + i * 0.33) % 1; m.scale.setScalar(1 + ph * 4); m.material.opacity = 0.6 * (1 - ph); });
    place();
    renderer.render(scene, camera);
    const w = el.clientWidth, h = el.clientHeight;
    labels.forEach(({ d, it }) => {
      v.set(it.x, it.h * ease((t - 0.15 - it.delay) / 1.0) + 1.2, it.z).project(camera);
      const x = (v.x * 0.5 + 0.5) * w, y = (-v.y * 0.5 + 0.5) * h;
      d.style.transform = `translate(${x}px, ${y}px)`; d.hidden = v.z > 1 || x < 0 || x > w || y < 0 || y > h;
    });
    raf = requestAnimationFrame(frame);
  }
  raf = requestAnimationFrame(frame);
  function destroy() { alive = false; cancelAnimationFrame(raf); ro.disconnect(); renderer.dispose(); }
  return { flyTo, reset, destroy, kmPerUnit, count: N };
}
