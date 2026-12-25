// The 3D studio: the stage, the camera, and the small helpers everything else is built from.
import * as T from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
export { T };
// 'short' is made vertical from the start, 'long' is wide. Same people, same rooms.
export const FORMAT = window.FORMAT || "short";
export const W = FORMAT === "long" ? 1920 : 1080,
  H = FORMAT === "long" ? 1080 : 1920,
  LINES = window.LINES;
// OWNER RULE: full HD, so it is sharp on a big TV. (2/3 = drawn smaller and enlarged: twice as fast, for quick looks.)
export const DRAW = window.DRAW || 1;
export const gl = new T.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
gl.setPixelRatio(1);
gl.setSize(Math.round(W * DRAW), Math.round(H * DRAW), false);
gl.shadowMap.enabled = true;
gl.shadowMap.type = T.PCFShadowMap;
gl.toneMapping = T.NeutralToneMapping;
gl.toneMappingExposure = 1;
export const sc = new T.Scene();
sc.background = new T.Color(0x8fcff5);
export const cam = new T.PerspectiveCamera(45, W / H, 0.05, 40);
export const M = (c, o = {}) => new T.MeshStandardMaterial({ color: c, roughness: 0.62, ...o });
export const rb = (w, h, d, r = 0.05, m, s = 3) => {
  const g = new T.Mesh(new RoundedBoxGeometry(w, h, d, s, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), m);
  g.castShadow = g.receiveShadow = true;
  return g;
};
export const at = (o, x, y, z, p) => {
  o.position.set(x, y, z);
  p && p.add(o);
  return o;
};
export const cv = (w, h, f) => {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  f(c.getContext("2d"), w, h);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  t.anisotropy = 1;
  return t;
};
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)),
  sm = (a, b, x) => {
    x = clamp((x - a) / (b - a));
    return x * x * (3 - 2 * x);
  },
  mix = (a, b, k) => a + (b - a) * k;
export const back = (a, b, x) => {
  x = clamp((x - a) / (b - a));
  const c = 1.7;
  return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2);
};
export const rnd = (n) => {
  const s = Math.sin(n * 127.1) * 43758.5453;
  return s - Math.floor(s);
};
export const mixc = (h, b, k) => {
  const n = parseInt(h.slice(1), 16),
    a = [n >> 16, (n >> 8) & 255, n & 255];
  return a.map((x, i) => Math.round(x + (b[i] - x) * k)).join(",");
};
