// What Kerry's world is made of: brick, stone, asphalt, roof, wood, grass, snow... all painted by code, with real bumps, so the light looks real on it.
import { T, rnd } from "./core.js";
const N = 512;
// noise that repeats at the edge
const lat = (x, y, p, s) => rnd(((x % p + p) % p) * 13.7 + ((y % p + p) % p) * 71.3 + s * 5.1);
export const noise = (x, y, p, s = 0) => { const i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v); return (lat(i, j, p, s) * (1 - a) + lat(i + 1, j, p, s) * a) * (1 - b) + (lat(i, j + 1, p, s) * (1 - a) + lat(i + 1, j + 1, p, s) * a) * b; };
export const fbm = (u, v, p, o = 4, s = 0) => { let r = 0, k = 0.5, q = p; for (let i = 0; i < o; i++) { r += k * noise(u * q, v * q, q, s + i); k *= 0.5; q *= 2; } return r; };
const rgb = (c) => { const q = new T.Color(c).convertLinearToSRGB(); return [q.r * 255, q.g * 255, q.b * 255]; };
// f(u, v) -> [r, g, b, height 0..1, roughness 0..1]
const paint = (f, bump = 2, n = N) => {
  const mk = () => { const c = document.createElement("canvas"); c.width = c.height = n; return c; }, C = mk(), H = new Float32Array(n * n), g = C.getContext("2d"), im = g.createImageData(n, n), R = mk(), gr = R.getContext("2d"), ir = gr.createImageData(n, n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const [r, q, b, h, k] = f(x / n, y / n), i = y * n + x; H[i] = h; im.data.set([r, q, b, 255], i * 4); ir.data.set([0, (k ?? 0.85) * 255, 0, 255], i * 4); }
  g.putImageData(im, 0, 0); gr.putImageData(ir, 0, 0);
  const B = mk(), gb = B.getContext("2d"), ib = gb.createImageData(n, n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = H[y * n + ((x + 1) % n)] - H[y * n + ((x + n - 1) % n)], c = H[((y + 1) % n) * n + x] - H[((y + n - 1) % n) * n + x], dx = -a * bump * 4, dy = c * bump * 4, l = Math.hypot(dx, dy, 1); ib.data.set([127.5 + (127.5 * dx) / l, 127.5 + (127.5 * dy) / l, 127.5 + 127.5 / l, 255], (y * n + x) * 4); }
  gb.putImageData(ib, 0, 0);
  const t = (c, s) => { const q = new T.CanvasTexture(c); q.wrapS = q.wrapT = T.RepeatWrapping; q.anisotropy = 1; if (s) q.colorSpace = T.SRGBColorSpace; return q; };
  return { map: t(C, 1), normalMap: t(B), roughnessMap: t(R) };
};
const make = (f, bump, size, o = {}) => { let m; return () => (m ||= Object.assign(new T.MeshStandardMaterial({ ...paint(f, bump), roughness: 1, ...o }), { userData: { size } })); };       // size = how many meters one tile covers
const sh = (c, k) => c.map((x) => Math.min(255, x * k));
const lerp = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
// stones of any form: the two nearest points
const cells = (u, v, p, s, j = 0.85) => { const x = u * p, y = v * p, i = Math.floor(x), k = Math.floor(y); let a = 9, b = 9, id = 0; for (let q = -1; q < 2; q++) for (let w = -1; w < 2; w++) { const X = i + q, Y = k + w, dx = X + 0.5 + (lat(X, Y, p, s) - 0.5) * j - x, dy = Y + 0.5 + (lat(X, Y, p, s + 3) - 0.5) * j - y, d = Math.hypot(dx, dy); if (d < a) (b = a), (a = d), (id = lat(X, Y, p, s + 7)); else if (d < b) b = d; } return [a, b, id]; };
const step = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const brick = (cols, mortar = 0xb8b0a4) => { const C = cols.map(rgb), O = rgb(mortar); return make((u, v) => {
  const rows = 12, y = v * rows, r = Math.floor(y), x = u * 6 + (r % 2) * 0.5, c = Math.floor(x), fx = x - c, fy = y - r, w = 0.018 * (0.7 + 0.8 * fbm(u, v, 24, 2)), e = Math.min(step(w, w + 0.03, fx) * step(w, w + 0.03, 1 - fx), step(w * 2.6, w * 2.6 + 0.09, fy) * step(w * 2.6, w * 2.6 + 0.09, 1 - fy));
  const id = lat(c, r, 6 * 12, 1 + r), col = sh(lerp(C[Math.floor(id * C.length)], C[0], 0.35), 0.8 + 0.28 * lat(c % 6, r, 97, 4) + 0.35 * (fbm(u, v, 32, 3) - 0.45)), n = fbm(u, v, 64, 2, 5);
  return [...lerp(sh(O, 0.75 + 0.4 * n), col, e), e * (0.8 + 0.2 * lat(c % 6, r, 50, 9)) + 0.18 * n, 0.92];
}, 3.2, 1.5)(); };
export const cobble = make((u, v) => { const [a, b, id] = cells(u + 0.012 * fbm(u, v, 8, 2), v + 0.012 * fbm(v, u, 8, 2), 7, 2), e = step(0.03, 0.14, b - a), n = fbm(u, v, 24, 4), c = lerp(rgb(0xa88e6e), rgb(id > 0.6 ? 0x8f8478 : 0xc2a680), id); return [...lerp(sh(rgb(0x4e4438), 0.7 + 0.6 * n), sh(c, 0.72 + 0.6 * n), e), e * (0.75 + 0.25 * n) + 0.1 * id, 0.72 + 0.25 * n]; }, 4, 3.4);
export const walk = make((u, v) => { const x = u * 2 % 1, y = v * 2 % 1, e = Math.min(step(0.004, 0.014, x) * step(0.004, 0.014, 1 - x), step(0.004, 0.014, y) * step(0.004, 0.014, 1 - y)), n = fbm(u, v, 12, 5), k = fbm(u, v, 90, 2, 3), cr = step(0.0, 0.012, Math.abs(fbm(u, v, 4, 5, 9) - 0.47)); return [...sh(rgb(0xa9a59c), (0.72 + 0.35 * n + 0.18 * k) * (0.55 + 0.45 * e) * (0.82 + 0.18 * cr)), e * 0.8 + 0.08 * k + 0.05 * cr, 0.9]; }, 2.2, 3.2);
export const asphalt = make((u, v) => { const n = fbm(u, v, 6, 5), k = rnd(Math.floor(u * 512) * 3.1 + Math.floor(v * 512) * 7.7), cr = step(0, 0.008, Math.abs(fbm(u, v, 3, 5, 4) - 0.48)); return [...sh(rgb(0x55575b), (0.7 + 0.35 * n + 0.3 * (k - 0.4)) * (0.72 + 0.28 * cr)), 0.5 * k + 0.4 * cr, 0.88]; }, 1.1, 4);
export const shingle = (c = 0x4c4f57) => { const C = rgb(c); return make((u, v) => { const rows = 10, y = v * rows, r = Math.floor(y), x = u * 9 + (r % 2) * 0.5 + 0.3 * lat(r, 1, 10, 2), q = Math.floor(x), fx = x - q, fy = y - r, id = lat(q % 9, r, 90, 5), n = fbm(u, v, 80, 2); return [...sh(C, (0.72 + 0.45 * id + 0.35 * (n - 0.4)) * (0.55 + 0.45 * step(0, 0.16, fy)) * (0.75 + 0.25 * step(0, 0.05, fx))), (1 - fy) * 0.7 + 0.12 * id + 0.12 * n, 0.95]; }, 2.6, 2.2)(); };
export const siding = (c = 0xe6e2d8) => { const C = rgb(c); return make((u, v) => { const y = v * 8, f = y - Math.floor(y), n = fbm(u, v * 6, 10, 3); return [...sh(C, (0.86 + 0.16 * n) * (0.6 + 0.4 * step(0, 0.1, f))), f < 0.06 ? 0 : 1 - f * 0.6, 0.7]; }, 2.4, 1.6)(); };
export const stucco = (c) => { const C = rgb(c); return make((u, v) => { const n = fbm(u, v, 5, 5), k = fbm(u, v, 40, 3, 2); return [...sh(C, 0.72 + 0.42 * n + 0.12 * k), 0.4 * k + 0.2 * n, 0.92]; }, 1.6, 3)(); };
export const wood = (c = 0x7a4a2a) => { const C = rgb(c); return make((u, v) => { const n = fbm(u * 1, v, 4, 3), g = 0.5 + 0.5 * Math.sin((u * 40 + 9 * fbm(u, v * 0.99, 4, 3, 5)) * 6.283 / 2), p = u * 5 % 1; return [...sh(C, (0.66 + 0.3 * g + 0.3 * n) * (0.6 + 0.4 * step(0, 0.03, p))), g * 0.4 + step(0, 0.04, p) * 0.6, 0.7]; }, 1.4, 1.4)(); };
export const bark = make((u, v) => { const k = Math.abs(fbm(u, v * 0.25, 16, 4) - 0.47) * 6, n = fbm(u, v, 30, 3); return [...sh(rgb(0x6a5442), 0.45 + 0.5 * Math.min(1, k) + 0.3 * n), Math.min(1, k), 0.95]; }, 3, 1);
export const stone = (c = 0xb9b2a6) => { const C = rgb(c); return make((u, v) => { const n = fbm(u, v, 6, 5), k = fbm(u, v, 60, 2); return [...sh(C, 0.66 + 0.5 * n + 0.12 * k), n * 0.6 + k * 0.3, 0.85]; }, 1.6, 2)(); };
export const grass = make((u, v) => { const n = fbm(u, v, 5, 5), k = fbm(u, v, 128, 1), q = fbm(u, v * 0.4, 100, 2, 6); return [...lerp(sh(rgb(0x3f6a24), 0.6 + 0.8 * q), sh(rgb(0x7d9a3e), 0.7 + 0.5 * k), n * 0.9), q * 0.9, 1]; }, 2.6, 3);
export const drygrass = make((u, v) => { const n = fbm(u, v, 5, 5), q = fbm(u, v * 0.4, 100, 2, 6); return [...lerp(sh(rgb(0x6b6a34), 0.6 + 0.7 * q), rgb(0xa8915a), n * 0.8), q * 0.9, 1]; }, 2.6, 3);
export const snow = make((u, v) => { const n = fbm(u, v, 4, 5), k = fbm(u, v, 60, 2, 4), s = rnd(Math.floor(u * 512) * 9.1 + Math.floor(v * 512) * 3.3) > 0.996 ? 10 : 0; return [232 + 18 * n + s, 238 + 14 * n + s, 250, n * 0.9 + k * 0.12, 0.62 + 0.3 * k]; }, 2.2, 5);
export const slush = make((u, v) => { const n = fbm(u, v, 6, 5), k = step(0.42, 0.56, n + 0.12 * Math.sin(u * 6.283 * 2)), a = fbm(u, v, 80, 2); return [...lerp(sh(rgb(0x4a4c52), 0.7 + 0.5 * a), sh([214, 220, 230], 0.86 + 0.25 * a), k), k * 0.6 + 0.2 * a, k ? 0.75 : 0.35]; }, 2.4, 5);
// a school: painted concrete blocks, shiny speckled floor, ceiling tiles, a gym floor, paper boards
export const block = (c = 0xe6dfc8, low = 0) => { const C = rgb(c), L = rgb(low || c); return make((u, v) => { const rows = 8, y = v * rows, r = Math.floor(y), x = u * 4 + (r % 2) * 0.5, fx = x - Math.floor(x), fy = y - r, e = Math.min(step(0.0, 0.035, fx) * step(0, 0.035, 1 - fx), step(0, 0.07, fy) * step(0, 0.07, 1 - fy)), n = fbm(u, v, 40, 3), k = fbm(u, v, 5, 3, 3); return [...sh(C, (0.8 + 0.22 * k + 0.1 * n) * (0.74 + 0.26 * e)), e * 0.7 + n * 0.3, 0.55 + 0.2 * n]; }, 1.7, 1.65)(); };
export const lino = (a = 0xd9d6cc, b = 0xa85a50) => { const A = rgb(a), B = rgb(b); return make((u, v) => { const x = Math.floor(u * 8), y = Math.floor(v * 8), fx = u * 8 - x, fy = v * 8 - y, e = Math.min(step(0, 0.012, fx) * step(0, 0.012, 1 - fx), step(0, 0.012, fy) * step(0, 0.012, 1 - fy)), k = rnd(Math.floor(u * 256) * 3.3 + Math.floor(v * 256) * 8.1), n = fbm(u, v, 6, 4), t = (x * 2 + y * 3) % 8 == 0 ? B : A, s = k > 0.93 ? 0.72 : k > 0.86 ? 1.12 : 1; return [...sh(t, (0.86 + 0.18 * n) * s * (0.7 + 0.3 * e)), e, 0.2 + 0.22 * n]; }, 0.6, 3.6)(); };
export const tiles = make((u, v) => { const x = u * 2 % 1, y = v * 2 % 1, e = Math.min(step(0.0, 0.03, x) * step(0, 0.03, 1 - x), step(0, 0.03, y) * step(0, 0.03, 1 - y)), h = rnd(Math.floor(u * 170) * 5.1 + Math.floor(v * 170) * 2.7) > 0.86 ? 0 : 1; return e < 0.5 ? [222, 222, 218, 1, 0.5] : [...sh([238, 236, 228], 0.8 + 0.2 * h), 0.4 + 0.4 * h, 0.95]; }, 1.4, 2.4);
export const court = make((u, v) => { const n = 16, x = u * n, i = Math.floor(x), f = x - i, y = v * 3 + lat(i, 1, n, 4) * 3, k = Math.floor(y), g = fbm(u * 3, v * 0.5, 40, 3, i), id = lat(i, k % 3, n, 8); return [...sh(rgb(0xd9a45e), (0.78 + 0.22 * id + 0.2 * (g - 0.4)) * (0.72 + 0.28 * step(0, 0.04, f)) * (0.8 + 0.2 * step(0, 0.02, y - k))), step(0, 0.05, f), 0.16 + 0.12 * g]; }, 0.7, 2.6);
export const cork = make((u, v) => { const n = fbm(u, v, 60, 3), k = fbm(u, v, 14, 3, 5); return [...sh(rgb(0xb98a52), 0.62 + 0.5 * n + 0.2 * k), n, 0.95]; }, 1.5, 1.2);
const fold = (u, v) => { let h = 0; for (let i = 0; i < 9; i++) { const a = 0.3 + i * 0.71, x = rnd(i) + 0.0, y = rnd(i * 3 + 1); let dx = ((u - x + 1.5) % 1) - 0.5, dy = ((v - y + 1.5) % 1) - 0.5; const p = dx * Math.cos(a) + dy * Math.sin(a), q = -dx * Math.sin(a) + dy * Math.cos(a); h += Math.exp(-(p * p) * 260 - q * q * 14) * (i % 2 ? 1 : -1); } return h; };
let FO, DE;
export const cloth = (c, o = {}) => { FO ||= paint((u, v) => { const f = fold(u, v), k = 0.5 + 0.25 * Math.sin(u * 512 * 1.57) + 0.25 * Math.sin(v * 512 * 1.57); const q = 232 + 16 * f + 6 * k; return [q, q, q, 0.5 + 0.5 * f + 0.04 * k, 0.92]; }, 5); return new T.MeshStandardMaterial({ ...FO, color: c, roughness: 1, ...o }); };
export const denim = (c) => { DE ||= paint((u, v) => { const f = fold(v, u), t = 0.5 + 0.5 * Math.sin((u + v) * 512 * 1.3), k = rnd(Math.floor(u * 256) * 3.7 + Math.floor(v * 128)), w = Math.exp(-((u - 0.5) ** 2 + (v - 0.45) ** 2) * 7); const q = 178 + 26 * t + 22 * k + 42 * w + 14 * f; return [q, q, q, 0.5 + 0.5 * f + 0.14 * t, 0.95]; }, 4); return new T.MeshStandardMaterial({ ...DE, color: c, roughness: 1 }); };
// a box whose picture always has its real size
export const wall = (w, h, d, m) => {
  const g = new T.BoxGeometry(w, h, d), s = m.userData?.size || 1, uv = g.attributes.uv, D = [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]];
  for (let i = 0; i < 24; i++) { const [a, b] = D[i >> 2]; uv.setXY(i, (uv.getX(i) * a) / s, (uv.getY(i) * b) / s); }
  const q = new T.Mesh(g, m); q.castShadow = q.receiveShadow = true; return q;
};
export const flat = (w, d, m) => { const g = new T.PlaneGeometry(w, d), s = m.userData?.size || 1, uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, (uv.getX(i) * w) / s, (uv.getY(i) * d) / s); const q = new T.Mesh(g, m); q.rotation.x = -Math.PI / 2; q.receiveShadow = true; return q; };
