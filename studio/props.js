// Simple things any story can use: ducks, pizza, a giant sock... One of them, or a hundred, with or without a silly face.
import { T, sc, M, rb, at, cv, clamp, rnd, sm } from "./core.js";
import { SILLY_EYES } from "./faces.js";
export const Z = new T.Group(); sc.add(Z);          // the stage: people and things stand in it
const dark = cv(128, 128, (g) => { const q = g.createRadialGradient(64, 64, 4, 64, 64, 62); q.addColorStop(0, "rgba(20,14,30,.42)"); q.addColorStop(1, "rgba(20,14,30,0)"); g.fillStyle = q; g.fillRect(0, 0, 128, 128); });
const blob = (x, z, w, d, p) => { const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshBasicMaterial({ map: dark, transparent: true, depthWrite: false })); m.rotation.x = -Math.PI / 2; at(m, x, 0.03, z, p); return m; };

const ball = new T.SphereGeometry(1, 28, 20),
  tube = new T.CylinderGeometry(1, 1, 1, 32),
  cone = new T.ConeGeometry(1, 1, 28),
  ring = new T.TorusGeometry(1, 0.36, 18, 40);
const put = (geo, c, x, y, z, a, b, d, g, o) => {
  const m = at(new T.Mesh(geo, M(c, o)), x, y, z, g);
  m.scale.set(a, b, d);
  m.castShadow = m.receiveShadow = true;
  return m;
};
const box = (w, h, d, r, c, x, y, z, g, o) => at(rb(w, h, d, r, M(c, o), 5), x, y, z, g);
// every thing is about 1 tall, stands on the floor and looks at the camera. f = where its face goes: [y, z, width]
const MAKE = {
  duck(g) {
    put(ball, 0xffd93b, 0, 0.32, -0.05, 0.36, 0.31, 0.44, g);
    put(ball, 0xffd93b, 0, 0.73, 0.14, 0.25, 0.24, 0.24, g);
    put(ball, 0xf5862c, 0, 0.67, 0.4, 0.13, 0.05, 0.13, g);
    for (const s of [-1, 1]) put(ball, 0xf7c51e, s * 0.34, 0.36, -0.08, 0.08, 0.18, 0.28, g);
    return [0.8, 0.375, 0.34];
  },
  chicken(g) {
    put(ball, 0xffffff, 0, 0.36, 0, 0.36, 0.34, 0.4, g);
    put(ball, 0xffffff, 0, 0.78, 0.12, 0.2, 0.22, 0.2, g);
    put(cone, 0xf5a62c, 0, 0.74, 0.36, 0.07, 0.17, 0.07, g).rotation.x = Math.PI / 2;
    for (let i = 0; i < 3; i++) put(ball, 0xe2352f, 0, 1.0, 0.2 - i * 0.09, 0.05, 0.08, 0.06, g);
    return [0.84, 0.315, 0.3];
  },
  pizza(g) {
    const p = at(new T.Group(), 0, 0.5, 0, g);
    put(tube, 0xd99a4e, 0, 0, 0, 0.5, 0.1, 0.5, p).rotation.x = Math.PI / 2;
    put(tube, 0xffd35a, 0, 0, 0.03, 0.42, 0.1, 0.42, p).rotation.x = Math.PI / 2;
    for (const [x, y] of [[-0.24, -0.22], [0.22, -0.26], [0, -0.33], [-0.3, 0.12], [0.31, 0.1], [0.05, 0.31]]) put(tube, 0xc93a2c, x, y, 0.075, 0.075, 0.03, 0.075, p).rotation.x = Math.PI / 2;
    return [0.52, 0.11, 0.5];
  },
  burger(g) {
    put(ball, 0xdf9a4a, 0, 0.62, 0, 0.5, 0.34, 0.46, g);
    put(tube, 0x6cbf3f, 0, 0.55, 0, 0.53, 0.06, 0.49, g);
    put(tube, 0xe2352f, 0, 0.48, 0, 0.47, 0.06, 0.44, g);
    put(tube, 0xffc93c, 0, 0.43, 0, 0.51, 0.04, 0.47, g);
    put(tube, 0x6b3a20, 0, 0.32, 0, 0.5, 0.17, 0.46, g);
    put(tube, 0xdf9a4a, 0, 0.12, 0, 0.48, 0.22, 0.44, g);
    return [0.72, 0.44, 0.5];
  },
  sandwich(g) {
    box(0.95, 0.16, 0.8, 0.06, 0xe9c58c, 0, 0.62, 0, g);
    box(1.0, 0.07, 0.85, 0.03, 0x7ccb4c, 0, 0.5, 0, g);
    box(0.96, 0.08, 0.82, 0.03, 0xf39aa0, 0, 0.42, 0, g);
    box(0.98, 0.05, 0.84, 0.02, 0xffd23f, 0, 0.35, 0, g);
    box(0.95, 0.26, 0.8, 0.06, 0xe9c58c, 0, 0.17, 0, g);
    return [0.2, 0.41, 0.42];
  },
  taco(g) {
    const m = put(ball, 0xf2b84b, 0, 0.34, 0, 0.55, 0.38, 0.22, g);
    m.position.z = 0.02;
    for (let i = 0; i < 9; i++) put(ball, [0x6cbf3f, 0xe2352f, 0xffd23f][i % 3], -0.4 + i * 0.1, 0.62 + 0.09 * Math.sin(i * 0.8), 0, 0.11, 0.1, 0.12, g);
    return [0.36, 0.25, 0.44];
  },
  donut(g) {
    const d = at(new T.Group(), 0, 0.5, 0, g);
    put(ring, 0xd99a52, 0, 0, -0.03, 0.36, 0.36, 0.42, d);
    put(ring, 0xff8ec4, 0, 0, 0.05, 0.355, 0.355, 0.36, d);
    for (let i = 0; i < 16; i++) box(0.075, 0.025, 0.025, 0.01, [0xffffff, 0x58c7f3, 0xffe04a, 0x8fe06a][i % 4], 0.37 * Math.cos(i * 0.4), 0.37 * Math.sin(i * 0.4), 0.18, d).rotation.z = i * 1.7;
    return [0.84, 0.22, 0.4];
  },
  banana(g) {
    for (let i = 0; i < 9; i++) {
      const a = -1.05 + i * 0.26;
      put(ball, i == 0 || i == 8 ? 0x6b4a1f : 0xffdc36, 0.62 - 0.62 * Math.cos(a) - 0.12, 0.5 + 0.52 * Math.sin(a), 0, 0.14 - 0.012 * Math.abs(i - 4), 0.15, 0.13, g);
    }
    return [0.56, 0.135, 0.24];
  },
  egg(g) {
    put(ball, 0xfff3dc, 0, 0.5, 0, 0.38, 0.5, 0.38, g);
    return [0.52, 0.385, 0.52];
  },
  pickle(g) {
    put(ball, 0x5fa23a, 0, 0.5, 0, 0.24, 0.5, 0.24, g);
    for (let i = 0; i < 14; i++) put(ball, 0x4c8a2c, 0.21 * Math.cos(i * 2.4), 0.16 + i * 0.05, 0.21 * Math.sin(i * 2.4), 0.04, 0.04, 0.04, g);
    return [0.6, 0.25, 0.4];
  },
  cake(g) {
    put(tube, 0xff9fcb, 0, 0.27, 0, 0.5, 0.42, 0.5, g);
    put(tube, 0xffffff, 0, 0.5, 0, 0.52, 0.09, 0.52, g);
    put(tube, 0xff9fcb, 0, 0.66, 0, 0.32, 0.26, 0.32, g);
    put(tube, 0xffffff, 0, 0.8, 0, 0.34, 0.07, 0.34, g);
    put(tube, 0x58c7f3, 0, 0.93, 0, 0.035, 0.22, 0.035, g);
    put(ball, 0xffb52e, 0, 1.08, 0, 0.045, 0.08, 0.045, g, { emissive: 0xff8a00, emissiveIntensity: 1 });
    return [0.29, 0.505, 0.52];
  },
  sock(g) {
    box(0.36, 0.66, 0.3, 0.12, 0xffffff, 0, 0.62, 0, g);
    box(0.36, 0.32, 0.62, 0.14, 0xffffff, 0, 0.17, 0.15, g);
    for (const y of [0.78, 0.66]) box(0.375, 0.06, 0.315, 0.03, 0xe2352f, 0, y, 0, g);
    return [0.44, 0.2, 0.34];
  },
  shoe(g) {
    box(0.42, 0.12, 0.98, 0.05, 0xffffff, 0, 0.07, 0, g);
    box(0.4, 0.34, 0.92, 0.15, 0xe2352f, 0, 0.27, -0.01, g);
    box(0.38, 0.4, 0.42, 0.13, 0xe2352f, 0, 0.5, -0.25, g);
    for (let i = 0; i < 3; i++) box(0.3, 0.035, 0.05, 0.015, 0xffffff, 0, 0.455, 0.02 + i * 0.11, g);
    return [0.28, 0.46, 0.36];
  },
  homework(g) {
    const map = cv(400, 500, (q) => {
      q.fillStyle = "#fff";
      q.fillRect(0, 0, 400, 500);
      q.strokeStyle = "#9cc4ee";
      q.lineWidth = 4;
      for (let y = 330; y < 490; y += 36) q.strokeRect(24, y, 352, 0);
      q.fillStyle = "#d8322c";
      q.font = "900 64px Montserrat";
      q.textAlign = "center";
      q.fillText("HOMEWORK", 200, 76, 360);
    });
    box(0.8, 1.0, 0.04, 0.015, 0xffffff, 0, 0.5, 0, g);
    at(new T.Mesh(new T.PlaneGeometry(0.79, 0.98), new T.MeshStandardMaterial({ map, roughness: 0.9 })), 0, 0.5, 0.0215, g);
    return [0.6, 0.03, 0.52];
  },
  gift(g) {
    box(0.85, 0.75, 0.85, 0.05, 0x7b4bdb, 0, 0.375, 0, g);
    box(0.17, 0.77, 0.87, 0.02, 0xffd23f, 0, 0.375, 0, g);
    box(0.92, 0.15, 0.92, 0.04, 0x8d5cf0, 0, 0.78, 0, g);
    for (const s of [-1, 1]) put(ball, 0xffd23f, s * 0.15, 0.94, 0, 0.17, 0.1, 0.1, g).rotation.z = s * 0.5;
    return [0.36, 0.44, 0.5];
  },
  remote(g) {
    box(0.36, 1.0, 0.16, 0.06, 0x23262f, 0, 0.5, 0, g);
    put(tube, 0xe2352f, 0, 0.88, 0.08, 0.055, 0.04, 0.055, g).rotation.x = Math.PI / 2;
    for (let i = 0; i < 9; i++) box(0.07, 0.05, 0.03, 0.015, 0xd7dbe4, -0.1 + (i % 3) * 0.1, 0.36 - ((i / 3) | 0) * 0.1, 0.085, g);
    return [0.62, 0.09, 0.32];
  },
  button(g) {
    box(0.95, 0.34, 0.95, 0.08, 0xffd23f, 0, 0.17, 0, g);
    put(tube, 0x33363f, 0, 0.37, 0, 0.38, 0.08, 0.38, g);
    put(ball, 0xe2241d, 0, 0.42, 0, 0.33, 0.3, 0.33, g, { roughness: 0.25 });
    return [0.17, 0.485, 0.34];
  },
  clock(g) {
    put(tube, 0xe2352f, 0, 0.5, 0, 0.42, 0.26, 0.42, g).rotation.x = Math.PI / 2;
    put(tube, 0xffffff, 0, 0.5, 0.02, 0.35, 0.26, 0.35, g).rotation.x = Math.PI / 2;
    for (const s of [-1, 1]) {
      put(ball, 0xffd23f, s * 0.27, 0.94, 0, 0.16, 0.13, 0.13, g);
      box(0.09, 0.2, 0.1, 0.03, 0x33363f, s * 0.26, 0.09, 0, g).rotation.z = s * 0.4;
    }
    return [0.5, 0.16, 0.52];
  },
  toilet(g) {
    box(0.62, 0.55, 0.24, 0.07, 0xffffff, 0, 0.74, -0.24, g, { roughness: 0.2 });
    put(tube, 0xffffff, 0, 0.2, 0.05, 0.2, 0.4, 0.24, g, { roughness: 0.2 });
    put(ball, 0xffffff, 0, 0.38, 0.12, 0.34, 0.16, 0.42, g, { roughness: 0.2 });
    put(tube, 0xf4f6fa, 0, 0.49, 0.12, 0.35, 0.05, 0.43, g, { roughness: 0.2 });
    box(0.12, 0.04, 0.05, 0.015, 0xc8cdd6, -0.2, 0.92, -0.1, g);
    return [0.78, -0.11, 0.44];
  },
  balloon(g) {
    put(ball, 0xf0433a, 0, 0.62, 0, 0.36, 0.42, 0.36, g, { roughness: 0.2 });
    put(cone, 0xf0433a, 0, 0.19, 0, 0.06, 0.08, 0.06, g);
    box(0.012, 0.3, 0.012, 0.005, 0xffffff, 0, 0.02, 0, g);
    return [0.66, 0.365, 0.44];
  },
  tv(g) {
    box(1.2, 0.8, 0.14, 0.05, 0x20232b, 0, 0.6, 0, g);
    box(1.08, 0.67, 0.03, 0.02, 0x58c7f3, 0, 0.61, 0.065, g, { emissive: 0x58c7f3, emissiveIntensity: 0.5 });
    box(0.5, 0.12, 0.3, 0.04, 0x20232b, 0, 0.08, 0, g);
    return [0.6, 0.09, 0.7];
  },
  monster(g) {
    put(ball, 0x8f5ce0, 0, 0.45, 0, 0.45, 0.46, 0.4, g, { roughness: 0.95 });
    for (let i = 0; i < 30; i++) put(cone, 0x7d4acd, 0.42 * Math.sin(i * 2.4) * Math.cos(i * 0.21 - 1), 0.47 + 0.42 * Math.sin(i * 0.21 - 1), -0.12 + 0.34 * Math.cos(i * 2.4) * Math.cos(i * 0.21 - 1) - 0.06, 0.07, 0.16, 0.07, g);
    for (const s of [-1, 1]) {
      put(cone, 0xffe9b8, s * 0.24, 0.94, 0, 0.07, 0.22, 0.07, g).rotation.z = -s * 0.35;
      put(ball, 0x8f5ce0, s * 0.2, 0.05, 0.1, 0.13, 0.08, 0.17, g);
    }
    return [0.56, 0.41, 0.6];
  },
  robot(g) {
    box(0.6, 0.45, 0.42, 0.07, 0xb9c4d2, 0, 0.32, 0, g, { metalness: 0.3 });
    box(0.7, 0.42, 0.46, 0.09, 0xd5dde8, 0, 0.78, 0, g, { metalness: 0.3 });
    box(0.03, 0.2, 0.03, 0.01, 0x6a7482, 0, 1.06, 0, g);
    put(ball, 0xf0433a, 0, 1.17, 0, 0.06, 0.06, 0.06, g);
    for (const s of [-1, 1]) {
      box(0.12, 0.38, 0.14, 0.05, 0x8d99a9, s * 0.38, 0.34, 0, g);
      box(0.2, 0.12, 0.3, 0.04, 0x6a7482, s * 0.17, 0.06, 0.04, g);
    }
    return [0.79, 0.24, 0.52];
  },
  lava(g) {
    for (let i = 0; i < 14; i++) put(ball, i % 3 ? 0xff5a1f : 0xffb52e, -0.5 + rnd(i) * 1.0, 0.05, -0.5 + rnd(i * 3) * 1.0, 0.28, 0.1 + 0.08 * rnd(i * 5), 0.28, g, { emissive: i % 3 ? 0xd62a00 : 0xff8a00, emissiveIntensity: 0.9, roughness: 0.35 });
    return [0.1, 0.62, 0.4];
  },
  book(g) {
    box(0.72, 1.0, 0.24, 0.03, 0x6d3bd1, 0, 0.5, 0, g);
    box(0.68, 0.94, 0.2, 0.02, 0xfff6e0, 0.03, 0.5, 0, g);
    for (const [x, y] of [[-0.3, 0.06], [0.3, 0.06], [-0.3, 0.94], [0.3, 0.94]]) box(0.12, 0.12, 0.26, 0.02, 0xffd23f, x, y, 0, g);
    return [0.55, 0.13, 0.5];
  },
  elevator(g) {
    box(1.0, 1.5, 0.3, 0.03, 0x8b95a5, 0, 0.75, -0.05, g, { metalness: 0.4 });
    for (const s of [-1, 1]) box(0.37, 1.2, 0.05, 0.01, 0xd3dae4, s * 0.19, 0.62, 0.11, g, { metalness: 0.5, roughness: 0.3 });
    box(0.4, 0.17, 0.04, 0.02, 0x1b1e26, 0, 1.36, 0.11, g);
    const n = at(new T.Mesh(new T.PlaneGeometry(0.36, 0.14), new T.MeshBasicMaterial({ map: cv(360, 140, (q) => {
      q.fillStyle = "#1b1e26";
      q.fillRect(0, 0, 360, 140);
      q.fillStyle = "#ff4a3a";
      q.font = "900 120px Montserrat";
      q.textAlign = "center";
      q.textBaseline = "middle";
      q.fillText("13", 180, 76);
    }) })), 0, 1.36, 0.133, g);
    n.renderOrder = 3;
    return [0.85, 0.14, 0.55];
  },
  vending(g) {
    box(0.85, 1.5, 0.5, 0.05, 0xe2352f, 0, 0.75, 0, g);
    box(0.52, 0.95, 0.03, 0.02, 0x14202e, -0.1, 0.92, 0.25, g);
    for (let i = 0; i < 12; i++) box(0.1, 0.17, 0.05, 0.025, [0x58c7f3, 0xffd23f, 0x7ddf8a, 0xc79bff][i % 4], -0.26 + (i % 4) * 0.107, 1.24 - ((i / 4) | 0) * 0.29, 0.27, g, { emissive: 0x333333 });
    box(0.5, 0.14, 0.04, 0.02, 0x14202e, -0.1, 0.24, 0.25, g);
    for (let i = 0; i < 6; i++) box(0.045, 0.045, 0.03, 0.01, 0xffffff, 0.25 + (i % 2) * 0.08, 1.05 - ((i / 2) | 0) * 0.09, 0.26, g);
    return [0.72, 0.31, 0.5];
  },
  tape(g) {
    const p = at(new T.Group(), 0, 0.45, 0, g);
    put(ring, 0xaeb6c2, 0, 0, 0, 0.33, 0.33, 0.62, p, { roughness: 0.35 });
    box(0.7, 0.02, 0.36, 0.008, 0xc9d0da, 0.42, -0.43, 0, p);
    return [0.79, 0.225, 0.3];
  },
  gum(g) {
    put(ball, 0xff7fc0, 0, 0.5, 0, 0.5, 0.5, 0.48, g, { roughness: 0.12, transparent: true, opacity: 0.93 });
    for (let i = 0; i < 7; i++) put(ball, 0xff7fc0, -0.42 + i * 0.14, 0.03, 0.12 * Math.sin(i * 2), 0.13, 0.05, 0.13, g, { roughness: 0.12 });
    return [0.52, 0.485, 0.56];
  },
  locker(g) {
    box(0.7, 1.5, 0.45, 0.03, 0x2b8ea0, 0, 0.75, 0, g);
    box(0.6, 1.36, 0.03, 0.02, 0x37a7ba, 0, 0.75, 0.225, g);
    for (let i = 0; i < 4; i++) box(0.34, 0.025, 0.02, 0.008, 0x1c6675, 0, 1.3 - i * 0.06, 0.245, g);
    box(0.05, 0.16, 0.05, 0.015, 0xe6edf2, 0.22, 0.7, 0.25, g);
    const n = at(new T.Mesh(new T.PlaneGeometry(0.3, 0.13), new T.MeshBasicMaterial({ map: cv(300, 130, (q) => {
      q.fillStyle = "#ffd23f";
      q.fillRect(0, 0, 300, 130);
      q.fillStyle = "#1b1e26";
      q.font = "900 96px Montserrat";
      q.textAlign = "center";
      q.textBaseline = "middle";
      q.fillText("100", 150, 70);
    }) })), 0, 1.02, 0.246, g);
    n.renderOrder = 3;
    return [0.55, 0.245, 0.42];
  },
  key(g) {
    const p = at(new T.Group(), 0, 0.5, 0, g);
    put(ring, 0xffc62e, 0, 0.27, 0, 0.17, 0.17, 0.17, p, { metalness: 0.5, roughness: 0.25 });
    box(0.1, 0.62, 0.1, 0.03, 0xffc62e, 0, -0.18, 0, p, { metalness: 0.5, roughness: 0.25 });
    for (const y of [-0.42, -0.27]) box(0.2, 0.09, 0.09, 0.02, 0xffc62e, 0.12, y, 0, p, { metalness: 0.5, roughness: 0.25 });
    return [0.77, 0.07, 0.26];
  },
  chocolate(g) {
    box(0.78, 1.0, 0.14, 0.03, 0x5b3118, 0, 0.5, 0, g, { roughness: 0.35 });
    for (let i = 0; i < 12; i++) box(0.21, 0.2, 0.08, 0.03, 0x6e3d20, -0.24 + (i % 3) * 0.24, 0.15 + ((i / 3) | 0) * 0.235, 0.07, g, { roughness: 0.3 });
    return [0.55, 0.115, 0.52];
  },
  beard(g) {
    for (let i = 0; i < 26; i++) {
      const a = (i / 25) * Math.PI,
        r = 0.42 - 0.1 * (i % 3);
      put(ball, i % 2 ? 0x1d1512 : 0x2a1f1a, r * Math.cos(a), 0.62 - 0.52 * Math.sin(a) * (0.7 + 0.3 * (i % 2)), 0.04 * (i % 3), 0.15, 0.16, 0.13, g, { roughness: 1 });
    }
    put(ball, 0x241a16, 0, 0.42, 0.02, 0.38, 0.32, 0.16, g, { roughness: 1 });
    return [0.45, 0.2, 0.46];
  },
  dog(g) {
    box(0.36, 0.34, 0.66, 0.14, 0xc98a4b, 0, 0.4, -0.08, g);
    box(0.46, 0.4, 0.38, 0.13, 0xd79a5a, 0, 0.78, 0.22, g);
    box(0.24, 0.17, 0.17, 0.06, 0xfff0dc, 0, 0.68, 0.45, g);
    put(ball, 0x2b1a10, 0, 0.74, 0.54, 0.055, 0.045, 0.04, g);
    for (const s of [-1, 1]) {
      box(0.11, 0.3, 0.15, 0.05, 0x8a5426, s * 0.25, 0.8, 0.2, g).rotation.z = s * 0.25;
      for (const z of [-0.3, 0.14]) box(0.12, 0.3, 0.13, 0.05, 0xc98a4b, s * 0.13, 0.14, z, g);
    }
    box(0.08, 0.3, 0.08, 0.04, 0xc98a4b, 0, 0.62, -0.42, g).rotation.x = -0.6;
    return [0.88, 0.415, 0.32];
  },
  spider(g) {
    put(ball, 0x2b2b3a, 0, 0.4, -0.1, 0.32, 0.28, 0.34, g);
    put(ball, 0x34344a, 0, 0.45, 0.2, 0.24, 0.22, 0.2, g);
    for (let i = 0; i < 8; i++) {
      const s = i % 2 ? 1 : -1,
        k = (i / 2) | 0;
      box(0.42, 0.055, 0.055, 0.025, 0x2b2b3a, s * 0.44, 0.52, 0.18 - k * 0.14, g).rotation.z = s * 0.55;
      box(0.055, 0.5, 0.055, 0.025, 0x2b2b3a, s * 0.62, 0.27, 0.18 - k * 0.14, g).rotation.z = s * 0.12;
    }
    return [0.48, 0.405, 0.4];
  },
  // ---------- monsters and other visitors
  slime(g) {
    put(ball, 0x6fe04a, 0, 0.36, 0, 0.52, 0.46, 0.46, g, { roughness: 0.14 });
    for (let i = 0; i < 9; i++) put(ball, 0x5fd03c, 0.46 * Math.cos(i * 0.7), 0.05, 0.4 * Math.sin(i * 0.7), 0.16, 0.07, 0.16, g, { roughness: 0.08 });
    for (const [x, y, k] of [[-0.24, 0.66, 0.07], [0.2, 0.74, 0.05], [0.32, 0.5, 0.06]]) put(ball, 0xb8ff94, x, y, 0.22, k, k, k * 0.6, g, { roughness: 0.05 });
    return [0.38, 0.46, 0.56];
  },
  ghost(g) {
    box(0.72, 0.72, 0.5, 0.24, 0xffffff, 0, 0.62, 0, g, { emissive: 0x8fb8ff, emissiveIntensity: 0.25 });
    for (let i = 0; i < 4; i++) box(0.17, 0.3 + 0.08 * (i % 2), 0.44, 0.07, 0xffffff, -0.27 + i * 0.18, 0.24, 0, g, { emissive: 0x8fb8ff, emissiveIntensity: 0.25 });
    for (const s of [-1, 1]) box(0.24, 0.13, 0.14, 0.06, 0xffffff, s * 0.44, 0.6, 0.06, g, { emissive: 0x8fb8ff, emissiveIntensity: 0.25 }).rotation.z = s * 0.5;
    return [0.68, 0.255, 0.52];
  },
  pumpkin(g) {
    for (let i = 0; i < 7; i++) put(ball, i % 2 ? 0xf5862c : 0xee7518, 0.22 * Math.cos(i * 0.9), 0.42, 0.18 * Math.sin(i * 0.9), 0.32, 0.42, 0.3, g);
    box(0.13, 0.26, 0.13, 0.04, 0x5f8a3a, 0.02, 0.9, 0, g).rotation.z = -0.25;
    return [0.44, 0.475, 0.56];
  },
  squid(g) {
    box(0.6, 0.66, 0.52, 0.24, 0xe0559a, 0, 0.74, 0, g);
    put(cone, 0xe0559a, 0, 1.08, 0, 0.34, 0.34, 0.3, g);
    for (let i = 0; i < 7; i++) {
      const x = -0.42 + i * 0.14;
      box(0.12, 0.44, 0.13, 0.055, i % 2 ? 0xe0559a : 0xcf4488, x, 0.26, 0.14 * Math.sin(i * 2), g).rotation.z = x * 0.9;
      box(0.2, 0.11, 0.13, 0.05, 0xcf4488, x * 1.35, 0.06, 0.14 * Math.sin(i * 2), g);
    }
    return [0.74, 0.265, 0.5];
  },
  bat(g) {
    box(0.4, 0.42, 0.34, 0.12, 0x4a3a63, 0, 0.5, 0, g);
    for (const s of [-1, 1]) {
      put(cone, 0x4a3a63, s * 0.14, 0.82, 0, 0.08, 0.24, 0.05, g);
      box(0.36, 0.26, 0.05, 0.02, 0x6a5390, s * 0.36, 0.56, -0.05, g).rotation.z = s * 0.35;
      box(0.3, 0.18, 0.05, 0.02, 0x5a457c, s * 0.62, 0.6, -0.05, g).rotation.z = s * -0.35;
      put(cone, 0xffffff, s * 0.06, 0.355, 0.17, 0.02, 0.07, 0.02, g).rotation.z = Math.PI;
      box(0.08, 0.1, 0.1, 0.03, 0x33284a, s * 0.1, 0.27, 0.02, g);
    }
    return [0.55, 0.175, 0.36];
  },
  coffin(g) {
    box(0.74, 0.9, 0.34, 0.03, 0x6b3f26, 0, 0.98, 0, g);
    box(0.56, 0.62, 0.34, 0.03, 0x6b3f26, 0, 0.32, 0, g);
    box(0.62, 0.78, 0.03, 0.02, 0x84502f, 0, 0.98, 0.17, g);
    box(0.44, 0.52, 0.03, 0.02, 0x84502f, 0, 0.32, 0.17, g);
    for (const s of [-1, 1]) box(0.06, 0.2, 0.06, 0.02, 0xf2b632, s * 0.33, 0.62, 0.18, g);
    return [1.02, 0.19, 0.5];
  },
  skeleton(g) {
    box(0.52, 0.46, 0.44, 0.13, 0xfbf6e6, 0, 0.98, 0, g);
    box(0.34, 0.14, 0.36, 0.04, 0xfbf6e6, 0, 0.72, 0.03, g);
    box(0.08, 0.34, 0.08, 0.02, 0xefe6cc, 0, 0.5, 0, g);
    for (let i = 0; i < 3; i++) box(0.4 - i * 0.05, 0.05, 0.2, 0.02, 0xfbf6e6, 0, 0.6 - i * 0.1, 0.02, g);
    for (const s of [-1, 1]) {
      box(0.07, 0.4, 0.07, 0.03, 0xfbf6e6, s * 0.29, 0.46, 0, g).rotation.z = s * 0.25;
      box(0.08, 0.32, 0.08, 0.03, 0xfbf6e6, s * 0.11, 0.18, 0, g);
      box(0.12, 0.06, 0.2, 0.02, 0xefe6cc, s * 0.11, 0.03, 0.05, g);
    }
    return [1.0, 0.225, 0.44];
  },
  ufo(g) {
    put(tube, 0xb9c4d6, 0, 0.42, 0, 0.62, 0.13, 0.62, g, { metalness: 0.4, roughness: 0.25 });
    put(ball, 0xb9c4d6, 0, 0.38, 0, 0.52, 0.16, 0.52, g, { metalness: 0.4, roughness: 0.25 });
    put(ball, 0x8ff0d8, 0, 0.56, 0, 0.36, 0.38, 0.36, g, { roughness: 0.05 });
    for (let i = 0; i < 10; i++) put(ball, i % 2 ? 0xffd34d : 0xff5a9a, 0.6 * Math.cos(i * 0.628), 0.42, 0.6 * Math.sin(i * 0.628), 0.055, 0.055, 0.055, g, { emissive: i % 2 ? 0xffb020 : 0xff2a7a, emissiveIntensity: 1 });
    return [0.7, 0.345, 0.42];
  },
  tomato(g) {
    put(ball, 0xe4322b, 0, 0.44, 0, 0.48, 0.42, 0.46, g, { roughness: 0.2 });
    for (let i = 0; i < 5; i++) box(0.3, 0.05, 0.1, 0.02, 0x4c9a35, 0.13 * Math.cos(i * 1.257), 0.86, 0.13 * Math.sin(i * 1.257), g).rotation.y = -i * 1.257;
    box(0.07, 0.16, 0.07, 0.02, 0x3f7f2c, 0, 0.94, 0, g);
    return [0.46, 0.455, 0.52];
  },
  garlic(g) {
    for (let i = 0; i < 6; i++) put(ball, i % 2 ? 0xfdf8ec : 0xefe6d6, 0.17 * Math.cos(i * 1.05), 0.34, 0.17 * Math.sin(i * 1.05), 0.27, 0.35, 0.27, g);
    put(cone, 0xf4ecdc, 0, 0.8, 0, 0.13, 0.44, 0.13, g);
    return [0.4, 0.42, 0.46];
  },
  cauldron(g) {
    put(ball, 0x2c2f3d, 0, 0.42, 0, 0.5, 0.42, 0.5, g, { roughness: 0.4 });
    put(tube, 0x3a3e50, 0, 0.76, 0, 0.47, 0.1, 0.47, g);
    put(tube, 0x86f04a, 0, 0.81, 0, 0.4, 0.04, 0.4, g, { emissive: 0x4ac010, emissiveIntensity: 0.6 });
    for (const [x, z, k] of [[-0.15, 0.1, 0.1], [0.16, 0.05, 0.13], [0.02, 0.2, 0.07]]) put(ball, 0xa8ff6a, x, 0.86, z, k, k, k, g, { emissive: 0x4ac010, emissiveIntensity: 0.5 });
    return [0.45, 0.505, 0.54];
  },
  snowman(g) {
    put(ball, 0xffffff, 0, 0.34, 0, 0.42, 0.36, 0.4, g);
    put(ball, 0xffffff, 0, 0.82, 0, 0.3, 0.28, 0.29, g);
    put(cone, 0xf5862c, 0, 0.8, 0.38, 0.05, 0.24, 0.05, g).rotation.x = Math.PI / 2;
    put(tube, 0x23262f, 0, 1.07, 0, 0.3, 0.04, 0.3, g);
    put(tube, 0x23262f, 0, 1.2, 0, 0.19, 0.24, 0.19, g);
    for (let i = 0; i < 3; i++) put(ball, 0x23262f, 0, 0.52 - i * 0.13, 0.37 + 0.02 * i, 0.035, 0.035, 0.03, g);
    return [0.88, 0.295, 0.34];
  },
  tooth(g) {
    box(0.72, 0.58, 0.46, 0.2, 0xffffff, 0, 0.7, 0, g, { roughness: 0.15 });
    for (const s of [-1, 1]) box(0.26, 0.5, 0.34, 0.11, 0xffffff, s * 0.2, 0.27, 0, g, { roughness: 0.15 });
    return [0.7, 0.235, 0.52];
  },
  pigeon(g) {
    put(ball, 0x8f9bb0, 0, 0.36, -0.05, 0.3, 0.29, 0.42, g);
    put(ball, 0x6f7c96, 0, 0.74, 0.16, 0.21, 0.22, 0.21, g);
    put(ball, 0x6fc0a0, 0, 0.57, 0.12, 0.2, 0.12, 0.2, g);
    put(cone, 0xf2b632, 0, 0.7, 0.4, 0.045, 0.14, 0.045, g).rotation.x = Math.PI / 2;
    for (const s of [-1, 1]) put(ball, 0x7c88a0, s * 0.28, 0.4, -0.08, 0.06, 0.19, 0.3, g), box(0.04, 0.16, 0.04, 0.01, 0xf0785a, s * 0.1, 0.06, 0, g);
    return [0.8, 0.355, 0.3];
  },
  cactus(g) {
    box(0.42, 1.0, 0.4, 0.18, 0x4fae5c, 0, 0.6, 0, g);
    for (const s of [-1, 1]) box(0.3, 0.17, 0.2, 0.08, 0x4fae5c, s * 0.3, 0.5 + 0.12 * s, 0, g), box(0.18, 0.38, 0.2, 0.08, 0x4fae5c, s * 0.42, 0.65 + 0.12 * s, 0, g);
    box(0.56, 0.24, 0.52, 0.05, 0xd9694f, 0, 0.12, 0, g);
    put(ball, 0xff7fb0, 0.05, 1.14, 0, 0.13, 0.08, 0.13, g);
    return [0.78, 0.21, 0.4];
  },
  bus(g) {
    box(1.25, 0.9, 0.9, 0.1, 0xffb52e, 0, 0.62, 0, g);
    box(1.27, 0.1, 0.92, 0.03, 0x2c3a5a, 0, 0.36, 0, g);
    box(1.05, 0.38, 0.03, 0.03, 0x9fd8f5, 0, 0.78, 0.45, g, { roughness: 0.1 });
    for (const s of [-1, 1]) {
      put(ball, 0xfff3c4, s * 0.48, 0.42, 0.45, 0.08, 0.08, 0.04, g, { emissive: 0xffd070, emissiveIntensity: 0.9 });
      put(tube, 0x20232b, s * 0.4, 0.17, 0.3, 0.17, 0.2, 0.17, g).rotation.z = Math.PI / 2;
    }
    const n = at(new T.Mesh(new T.PlaneGeometry(0.62, 0.15), new T.MeshBasicMaterial({ map: cv(620, 150, (q) => {
      q.fillStyle = "#1b1e26";
      q.fillRect(0, 0, 620, 150);
      q.fillStyle = "#ffd23f";
      q.font = "900 110px Montserrat";
      q.textAlign = "center";
      q.textBaseline = "middle";
      q.fillText("NOWHERE", 310, 82, 590);
    }) })), 0, 1.04, 0.455, g);
    n.renderOrder = 3;
    return [0.72, 0.47, 0.62];
  },
  moon(g) {
    put(ball, 0xffe9b0, 0, 0.5, 0, 0.5, 0.5, 0.5, g, { emissive: 0xffc860, emissiveIntensity: 0.35 });
    for (const [x, y, k] of [[-0.3, 0.72, 0.1], [0.32, 0.26, 0.12], [0.26, 0.82, 0.07], [-0.25, 0.2, 0.08]]) put(ball, 0xe8c67c, x, y, 0.3, k, k, 0.08, g);
    return [0.52, 0.49, 0.54];
  },
  mushroom(g) {
    box(0.4, 0.56, 0.38, 0.15, 0xfff3dc, 0, 0.28, 0, g);
    put(ball, 0xe2352f, 0, 0.6, 0, 0.54, 0.4, 0.52, g);
    for (const [x, y, z] of [[0, 0.86, 0.34], [-0.36, 0.72, 0.26], [0.36, 0.74, 0.24], [0.14, 0.98, 0.1]]) put(ball, 0xffffff, x, y, z, 0.1, 0.08, 0.08, g);
    return [0.3, 0.2, 0.34];
  },
  crab(g) {
    put(ball, 0xf0583a, 0, 0.34, 0, 0.46, 0.28, 0.34, g);
    for (const s of [-1, 1]) {
      box(0.1, 0.34, 0.1, 0.04, 0xf0583a, s * 0.48, 0.5, 0.05, g).rotation.z = s * -0.5;
      put(ball, 0xf0583a, s * 0.6, 0.78, 0.05, 0.18, 0.21, 0.12, g);
      box(0.06, 0.22, 0.16, 0.01, 0x9c2a18, s * 0.6, 0.92, 0.05, g);
      for (let i = 0; i < 3; i++) box(0.3, 0.06, 0.06, 0.025, 0xd6452a, s * 0.45, 0.14, -0.14 + i * 0.14, g).rotation.z = s * -0.5;
    }
    return [0.4, 0.335, 0.42];
  },
  hamster(g) {
    put(ball, 0xe8a860, 0, 0.42, 0, 0.44, 0.42, 0.4, g);
    put(ball, 0xfff3dc, 0, 0.32, 0.14, 0.32, 0.3, 0.3, g);
    for (const s of [-1, 1]) {
      put(ball, 0xe8a860, s * 0.27, 0.82, 0, 0.12, 0.12, 0.06, g);
      put(ball, 0xffb5c5, s * 0.27, 0.82, 0.04, 0.07, 0.07, 0.04, g);
      put(ball, 0xe8a860, s * 0.2, 0.05, 0.22, 0.11, 0.06, 0.16, g);
      put(ball, 0xe8a860, s * 0.24, 0.3, 0.36, 0.08, 0.08, 0.08, g);
    }
    return [0.56, 0.42, 0.5];
  },
  statue(g) {
    box(0.8, 0.32, 0.6, 0.03, 0x9aa3b2, 0, 0.16, 0, g);
    box(0.42, 0.46, 0.3, 0.05, 0xc3cad6, 0, 0.55, 0, g);
    box(0.44, 0.4, 0.38, 0.09, 0xc3cad6, 0, 0.98, 0, g);
    box(0.6, 0.05, 0.54, 0.02, 0xaab2c0, 0, 1.19, 0, g);
    box(0.4, 0.26, 0.36, 0.04, 0xaab2c0, 0, 1.33, 0, g);
    box(0.13, 0.44, 0.15, 0.05, 0xc3cad6, 0.31, 0.78, 0, g).rotation.z = -0.5;
    box(0.13, 0.4, 0.15, 0.05, 0xc3cad6, -0.28, 0.54, 0, g);
    return [1.0, 0.195, 0.4];
  },
  whale(g) {
    put(ball, 0x4f8fd8, 0, 0.46, -0.1, 0.62, 0.46, 0.7, g);
    put(ball, 0xe6f2fc, 0, 0.32, 0.06, 0.52, 0.32, 0.6, g);
    for (const s of [-1, 1]) {
      put(ball, 0x4380c8, s * 0.62, 0.26, 0.1, 0.2, 0.07, 0.15, g).rotation.z = s * -0.5;
      put(ball, 0x4380c8, s * 0.2, 0.92, -0.7, 0.24, 0.08, 0.15, g).rotation.z = s * 0.5;
    }
    box(0.16, 0.5, 0.16, 0.07, 0x4f8fd8, 0, 0.68, -0.7, g);
    for (const s of [-1, 0, 1]) box(0.06, 0.26, 0.06, 0.025, 0x9fdcff, s * 0.09, 1.02 - 0.03 * Math.abs(s), 0.02, g).rotation.z = s * -0.5;
    return [0.52, 0.605, 0.62];
  },
  turkey(g) {
    for (let i = 0; i < 9; i++) {
      const q = -1.25 + i * 0.3125;
      box(0.2, 0.62, 0.06, 0.03, [0xb5532a, 0xe08a35, 0x8a3b22][i % 3], 0.42 * Math.sin(q), 0.5 + 0.4 * Math.cos(q), -0.2, g).rotation.z = -q;
    }
    put(ball, 0x7a4526, 0, 0.36, 0, 0.34, 0.34, 0.36, g);
    put(ball, 0x8a5230, 0, 0.74, 0.16, 0.19, 0.2, 0.18, g);
    put(cone, 0xf5a62c, 0, 0.7, 0.38, 0.05, 0.15, 0.05, g).rotation.x = Math.PI / 2;
    put(ball, 0xe2352f, 0.04, 0.6, 0.36, 0.045, 0.1, 0.04, g);
    for (const s of [-1, 1]) box(0.05, 0.16, 0.05, 0.015, 0xf5a62c, s * 0.12, 0.06, 0.05, g);
    return [0.8, 0.345, 0.28];
  },
  cat(g) {
    box(0.34, 0.4, 0.5, 0.14, 0xf0953c, 0, 0.32, -0.06, g);
    box(0.5, 0.42, 0.38, 0.13, 0xf5a552, 0, 0.74, 0.16, g);
    for (const s of [-1, 1]) {
      put(cone, 0xf0953c, s * 0.17, 1.02, 0.14, 0.09, 0.2, 0.07, g);
      for (const z of [-0.2, 0.12]) box(0.11, 0.22, 0.12, 0.045, 0xf0953c, s * 0.11, 0.1, z, g);
      for (const y of [0.64, 0.7]) box(0.2, 0.012, 0.012, 0.005, 0xffffff, s * 0.3, y, 0.35, g).rotation.z = s * (y - 0.67) * 5;
    }
    for (let i = 0; i < 3; i++) box(0.36, 0.05, 0.1, 0.02, 0xc96f22, 0, 0.53, -0.2 + i * 0.14, g);
    box(0.09, 0.42, 0.09, 0.04, 0xf0953c, 0.12, 0.62, -0.32, g).rotation.z = -0.3;
    return [0.78, 0.355, 0.4];
  },
  cow(g) {
    box(0.56, 0.44, 0.72, 0.14, 0xffffff, 0, 0.46, -0.12, g);
    for (const [x, y, z] of [[0.24, 0.52, -0.2], [-0.25, 0.42, 0], [0.1, 0.65, -0.3]]) box(0.16, 0.16, 0.2, 0.05, 0x2a2a33, x, y, z, g);
    box(0.44, 0.42, 0.32, 0.12, 0xffffff, 0, 0.8, 0.28, g);
    box(0.36, 0.17, 0.16, 0.06, 0xffb5c5, 0, 0.67, 0.42, g);
    for (const s of [-1, 1]) {
      box(0.17, 0.1, 0.06, 0.03, 0x2a2a33, s * 0.29, 0.92, 0.24, g).rotation.z = s * 0.3;
      put(cone, 0xf0e2c0, s * 0.13, 1.08, 0.26, 0.04, 0.14, 0.04, g);
      for (const z of [-0.36, 0.12]) box(0.13, 0.28, 0.13, 0.03, 0xffffff, s * 0.19, 0.14, z, g);
    }
    return [0.9, 0.445, 0.32];
  },
  fish(g) {
    put(ball, 0xff8a3c, 0, 0.45, 0, 0.4, 0.38, 0.3, g);
    for (const s of [-1, 1]) {
      box(0.24, 0.24, 0.06, 0.04, 0xffb347, s * 0.44, 0.42, 0, g).rotation.z = s * 0.78;
      box(0.1, 0.14, 0.1, 0.03, 0xffb347, s * 0.14, 0.06, 0.04, g);
    }
    box(0.36, 0.2, 0.06, 0.04, 0xffb347, 0, 0.86, 0, g);
    for (const x of [-0.24, 0.24]) box(0.06, 0.5, 0.06, 0.02, 0xffffff, x, 0.45, 0.19, g);
    return [0.5, 0.305, 0.44];
  },
  frog(g) {
    put(ball, 0x5fc04a, 0, 0.32, 0, 0.46, 0.32, 0.4, g);
    for (const s of [-1, 1]) {
      put(ball, 0x5fc04a, s * 0.22, 0.62, 0.12, 0.15, 0.14, 0.14, g);
      put(ball, 0x4fa83c, s * 0.42, 0.18, -0.05, 0.16, 0.19, 0.24, g);
      box(0.24, 0.06, 0.2, 0.03, 0x4fa83c, s * 0.36, 0.04, 0.26, g);
    }
    put(ball, 0xe4f7c8, 0, 0.24, 0.12, 0.34, 0.22, 0.31, g);
    return [0.5, 0.41, 0.5];
  },
  cloud(g) {
    for (const [x, y, k] of [[0, 0.52, 0.34], [-0.32, 0.42, 0.25], [0.32, 0.44, 0.26], [-0.14, 0.7, 0.24], [0.17, 0.68, 0.26]]) box(k * 2, k * 1.8, k * 1.7, k * 0.6, 0xffffff, x, y, 0, g, { emissive: 0xbfd8ff, emissiveIntensity: 0.15 });
    return [0.5, 0.31, 0.5];
  },
  potato(g) {
    put(ball, 0xc9995a, 0, 0.46, 0, 0.4, 0.46, 0.36, g, { roughness: 0.95 });
    for (const [x, y] of [[-0.2, 0.75], [0.25, 0.3], [0.17, 0.78], [-0.27, 0.32]]) put(ball, 0xa87b42, x, y, 0.24, 0.05, 0.04, 0.04, g);
    return [0.5, 0.365, 0.5];
  },
  // the city's own
  money(g) { for (let i = 0; i < 5; i++) box(0.95, 0.12, 0.5, 0.02, i % 2 ? 0x3fbf5a : 0x35a84e, 0.02 * (i % 2), 0.08 + i * 0.125, 0, g); box(0.2, 0.66, 0.53, 0.02, 0xfff3c4, 0, 0.34, 0, g); return [0.36, 0.275, 0.3]; },
  phone(g) { box(0.56, 1.05, 0.09, 0.08, 0x17181f, 0, 0.54, 0, g); box(0.5, 0.92, 0.02, 0.05, 0x38c8ff, 0, 0.55, 0.045, g, { emissive: 0x1a8af0, emissiveIntensity: 0.7 }); box(0.16, 0.03, 0.02, 0.01, 0x17181f, 0, 0.96, 0.055, g); return [0.6, 0.06, 0.44]; },
  trophy(g) { const o = { metalness: 0.7, roughness: 0.25, emissive: 0x6a3a00, emissiveIntensity: 0.4 }; box(0.6, 0.18, 0.5, 0.03, 0x3a2418, 0, 0.09, 0, g); box(0.16, 0.24, 0.16, 0.04, 0xffc02e, 0, 0.29, 0, g, o); box(0.6, 0.5, 0.5, 0.14, 0xffc02e, 0, 0.66, 0, g, o); for (const s of [-1, 1]) { const m = put(ring, 0xffc02e, s * 0.38, 0.7, 0, 0.14, 0.17, 0.1, g, o); } return [0.68, 0.255, 0.42]; },
  crown(g) { const o = { metalness: 0.7, roughness: 0.25, emissive: 0x6a3a00, emissiveIntensity: 0.4 }; box(0.9, 0.3, 0.8, 0.05, 0xffc02e, 0, 0.17, 0, g, o); for (let i = 0; i < 8; i++) { const a = i * 0.785; put(cone, 0xffc02e, Math.cos(a) * 0.36, 0.48, Math.sin(a) * 0.32, 0.13, 0.42, 0.13, g, o); put(ball, [0xff2a4a, 0x2a9af0][i % 2], Math.cos(a) * 0.36, 0.72, Math.sin(a) * 0.32, 0.06, 0.06, 0.06, g); } return [0.17, 0.41, 0.34]; },
  shark(g) { put(ball, 0x4a78b8, 0, 0.42, 0, 0.42, 0.38, 0.85, g); put(ball, 0xf0f6ff, 0, 0.32, 0.05, 0.38, 0.3, 0.78, g); const f = put(cone, 0x3f68a4, 0, 0.92, -0.1, 0.1, 0.5, 0.28, g); f.rotation.x = -0.35; for (const s of [-1, 1]) { const q = put(cone, 0x3f68a4, s * 0.5, 0.26, 0.05, 0.12, 0.5, 0.24, g); q.rotation.z = -s * 1.9; } const t = put(cone, 0x3f68a4, 0, 0.62, -0.95, 0.08, 0.6, 0.24, g); t.rotation.x = -0.6; return [0.44, 0.83, 0.42]; },
  boombox(g) { box(1.25, 0.68, 0.36, 0.06, 0xff3a7a, 0, 0.36, 0, g); for (const s of [-1, 1]) { put(tube, 0x20222c, s * 0.38, 0.34, 0.18, 0.24, 0.06, 0.24, g).rotation.x = Math.PI / 2; put(tube, 0xffd02a, s * 0.38, 0.34, 0.21, 0.1, 0.04, 0.1, g).rotation.x = Math.PI / 2; } box(0.36, 0.2, 0.05, 0.02, 0x2af0e0, 0, 0.5, 0.18, g, { emissive: 0x2af0e0, emissiveIntensity: 0.8 }); box(0.9, 0.08, 0.1, 0.03, 0x20222c, 0, 0.86, 0, g); return [0.3, 0.19, 0.24]; },
  dice(g) { box(0.85, 0.85, 0.85, 0.12, 0xffffff, 0, 0.44, 0, g); for (const [x, y] of [[-0.24, 0.24], [0.24, -0.24], [0, 0]]) { put(ball, 0xe0203a, 0.43, 0.44 + y, x, 0.04, 0.08, 0.08, g); put(ball, 0xe0203a, x, 0.87, y, 0.08, 0.03, 0.08, g); } return [0.46, 0.43, 0.6]; },
  diamond(g) { const o = { roughness: 0.05, metalness: 0.2, emissive: 0x2ac8ff, emissiveIntensity: 0.35 }; const a = at(new T.Mesh(new T.CylinderGeometry(0.34, 0.6, 0.26, 8), M(0x9aeeff, { ...o, flatShading: true })), 0, 0.86, 0, g), b = at(new T.Mesh(new T.CylinderGeometry(0.6, 0.01, 0.72, 8), M(0x7ae0ff, { ...o, flatShading: true })), 0, 0.37, 0, g); a.castShadow = b.castShadow = true; return [0.7, 0.52, 0.4]; },
  car(g) { box(0.62, 0.3, 1.3, 0.08, 0xff2a4a, 0, 0.27, 0, g); box(0.54, 0.24, 0.66, 0.08, 0x14304a, 0, 0.52, -0.08, g); for (const s of [-1, 1]) for (const z of [-0.4, 0.42]) put(tube, 0x18181f, s * 0.29, 0.14, z, 0.14, 0.1, 0.14, g).rotation.z = Math.PI / 2; for (const s of [-1, 1]) box(0.14, 0.09, 0.03, 0.02, 0xfff4c0, s * 0.2, 0.3, 0.65, g, { emissive: 0xfff0a0, emissiveIntensity: 1 }); return [0.5, 0.26, 0.4]; },
  mic(g) { put(tube, 0x20222c, 0, 0.36, 0, 0.09, 0.72, 0.09, g); put(ball, 0xc8d0dc, 0, 0.84, 0, 0.24, 0.26, 0.24, g, { metalness: 0.6, roughness: 0.35 }); box(0.36, 0.08, 0.36, 0.03, 0xffc02e, 0, 0.66, 0, g); return [0.86, 0.245, 0.34]; },
  crate(g) { box(0.95, 0.95, 0.95, 0.03, 0xc88a4a, 0, 0.48, 0, g); for (const y of [0.1, 0.86]) box(1.0, 0.14, 1.0, 0.02, 0x9a622e, 0, y, 0, g); for (const s of [-1, 1]) box(0.14, 0.9, 1.0, 0.02, 0x9a622e, s * 0.43, 0.48, 0, g); return [0.48, 0.51, 0.5]; },
  basketball(g) { put(ball, 0xf07a22, 0, 0.46, 0, 0.46, 0.46, 0.46, g); for (const r of [0, Math.PI / 2]) { const m = put(new T.TorusGeometry(1, 0.03, 8, 40), 0x2a1408, 0, 0.46, 0, 0.462, 0.462, 0.462, g); m.rotation.y = r; } return [0.46, 0.47, 0.52]; },
  bed(g) { box(1.2, 0.26, 1.7, 0.05, 0x8a5a34, 0, 0.18, 0, g); box(1.1, 0.24, 1.6, 0.09, 0xffffff, 0, 0.4, 0, g); box(1.14, 0.12, 1.0, 0.05, 0x2a9af0, 0, 0.52, 0.3, g); box(0.7, 0.16, 0.36, 0.07, 0xffffff, 0, 0.56, -0.55, g); box(1.2, 0.8, 0.12, 0.05, 0x8a5a34, 0, 0.5, -0.86, g); return [0.2, 0.86, 0.4]; },
  reindeer(g) { const b = 0x8a5a34; put(ball, b, 0, 0.42, -0.1, 0.24, 0.2, 0.34, g); put(ball, 0xe9d8bc, 0, 0.4, 0.16, 0.13, 0.15, 0.1, g); for (const [x, z] of [[-0.13, 0.08], [0.13, 0.08], [-0.13, -0.3], [0.13, -0.3]]) put(tube, b, x, 0.15, z, 0.045, 0.3, 0.045, g); put(tube, b, 0, 0.6, 0.12, 0.09, 0.26, 0.09, g).rotation.x = 0.35; put(ball, b, 0, 0.8, 0.2, 0.18, 0.18, 0.19, g); put(ball, 0xd9b184, 0, 0.72, 0.36, 0.1, 0.075, 0.1, g); put(ball, 0xff2a1a, 0, 0.745, 0.46, 0.05, 0.045, 0.05, g, { emissive: 0xff2010, emissiveIntensity: 1.8 }); for (const s of [-1, 1]) { put(ball, b, s * 0.21, 0.86, 0.15, 0.1, 0.04, 0.05, g).rotation.z = s * 0.4; for (const [x, y, r, l] of [[0.14, 1.06, 0.45, 0.28], [0.24, 1.18, 0.1, 0.18], [0.13, 1.14, -0.5, 0.14]]) put(tube, 0x6a4a2a, s * x, y, 0.14, 0.018, l, 0.018, g).rotation.z = -s * r; } put(ball, 0xffffff, 0, 0.5, -0.44, 0.06, 0.07, 0.06, g); return [0.86, 0.4, 0.26]; },
  gingerbread(g) { const c = 0xb5702e, w = 0xfff6ea; put(ball, c, 0, 0.83, 0, 0.21, 0.21, 0.07, g); box(0.34, 0.42, 0.13, 0.06, c, 0, 0.47, 0, g); for (const s of [-1, 1]) { box(0.34, 0.15, 0.13, 0.06, c, s * 0.27, 0.56, 0, g).rotation.z = s * 0.35; box(0.16, 0.34, 0.13, 0.06, c, s * 0.11, 0.17, 0, g).rotation.z = s * 0.12; put(tube, w, s * 0.37, 0.6, 0.06, 0.012, 0.13, 0.012, g).rotation.z = s * 0.35; put(tube, w, s * 0.125, 0.08, 0.06, 0.012, 0.14, 0.012, g).rotation.z = 1.57; } for (const [y, q] of [[0.6, 0xd8262e], [0.48, 0x2aa04a], [0.36, 0xd8262e]]) put(ball, q, 0, y, 0.07, 0.035, 0.035, 0.03, g); return [0.84, 0.085, 0.32]; },
  candycane(g) { const C = [0xd8161e, 0xffffff]; for (let i = 0; i < 9; i++) put(tube, C[i % 2], 0, 0.04 + i * 0.08, 0, 0.075, 0.082, 0.075, g); for (let i = 0; i < 9; i++) { const a = Math.PI * (i / 8); const m = put(tube, C[(i + 1) % 2], 0.17 - 0.17 * Math.cos(a), 0.74 + 0.17 * Math.sin(a), 0, 0.075, 0.09, 0.075, g); m.rotation.z = -a; } return [0.42, 0.085, 0.22]; },
  ornament(g) { put(ball, 0xd01828, 0, 0.44, 0, 0.43, 0.43, 0.43, g, { metalness: 0.75, roughness: 0.18 }); put(tube, 0xe8b84a, 0, 0.89, 0, 0.1, 0.1, 0.1, g, { metalness: 0.9, roughness: 0.25 }); put(ring, 0xe8b84a, 0, 0.99, 0, 0.06, 0.06, 0.04, g, { metalness: 0.9 }); return [0.5, 0.435, 0.5]; },
  sleigh(g) { const r = 0xb8141e, o = 0xe8b84a; box(0.7, 0.36, 1.0, 0.1, r, 0, 0.42, -0.05, g); box(0.7, 0.42, 0.16, 0.07, r, 0, 0.72, -0.5, g).rotation.x = -0.2; box(0.58, 0.1, 0.4, 0.04, 0x5a2a14, 0, 0.62, -0.25, g); box(0.72, 0.36, 0.12, 0.05, r, 0, 0.6, 0.47, g).rotation.x = 0.35; for (const s of [-1, 1]) { box(0.05, 0.05, 1.3, 0.02, o, s * 0.31, 0.06, 0.02, g, { metalness: 0.8 }); for (const z of [-0.35, 0.3]) put(tube, o, s * 0.31, 0.16, z, 0.025, 0.2, 0.025, g); put(ring, o, s * 0.31, 0.2, 0.68, 0.14, 0.14, 0.06, g).rotation.y = 1.57; } return [0.62, 0.55, 0.36]; },
  cookie(g) { const p = at(new T.Group(), 0, 0.46, 0, g); put(tube, 0xc98a48, 0, 0, 0, 0.45, 0.13, 0.45, p).rotation.x = 1.57; for (let i = 0; i < 9; i++) put(ball, 0x3a2014, 0.34 * Math.cos(i * 0.7) * (i % 2 ? 1 : 0.8), 0.36 * Math.sin(i * 0.7), 0.07, 0.05, 0.05, 0.03, p); return [0.46, 0.085, 0.42]; },
  snowball(g) { put(ball, 0xf4f8ff, 0, 0.45, 0, 0.45, 0.44, 0.45, g); for (let i = 0; i < 12; i++) put(ball, 0xffffff, 0.38 * Math.sin(i * 2.4), 0.45 + 0.36 * Math.cos(i * 0.5), 0.2 * Math.cos(i * 2.4), 0.12, 0.1, 0.12, g); return [0.48, 0.45, 0.46]; },
  xmastree(g) { put(tube, 0x6a4a2a, 0, 0.08, 0, 0.07, 0.16, 0.07, g); for (let i = 0; i < 4; i++) put(cone, i % 2 ? 0x1f6a34 : 0x24783c, 0, 0.3 + i * 0.19, 0, 0.42 - i * 0.09, 0.34, 0.42 - i * 0.09, g); for (let i = 0; i < 16; i++) { const k = i / 16, r = 0.4 * (1 - k); put(ball, [0xe0202a, 0xffc82a, 0x3a8af0, 0xff5ab0][i % 4], r * Math.sin(i * 2.4), 0.2 + k * 0.68, r * Math.cos(i * 2.4), 0.035, 0.035, 0.035, g, { emissive: [0xe0202a, 0xffc82a, 0x3a8af0, 0xff5ab0][i % 4], emissiveIntensity: 0.8 }); } put(ball, 0xffd23a, 0, 1.06, 0, 0.08, 0.08, 0.05, g, { emissive: 0xffb01a, emissiveIntensity: 1.5 }); return [0.42, 0.4, 0.38]; },
  icecream(g) { put(cone, 0xd99a4e, 0, 0.28, 0, 0.2, 0.56, 0.2, g).rotation.x = Math.PI; put(ball, 0xff9ac0, 0, 0.62, 0, 0.26, 0.24, 0.26, g); put(ball, 0xfff2d8, 0, 0.88, 0, 0.2, 0.18, 0.2, g); put(ball, 0xe0202a, 0, 1.08, 0, 0.06, 0.06, 0.06, g); return [0.64, 0.265, 0.34]; },
  bunny(g) { const w = 0xf6f0e8; put(ball, w, 0, 0.27, 0, 0.27, 0.27, 0.25, g); put(ball, w, 0, 0.62, 0.05, 0.22, 0.21, 0.2, g); for (const s of [-1, 1]) { put(ball, w, s * 0.09, 0.95, 0, 0.06, 0.22, 0.045, g).rotation.z = -s * 0.12; put(ball, 0xffb0c0, s * 0.09, 0.95, 0.035, 0.035, 0.16, 0.02, g).rotation.z = -s * 0.12; put(ball, w, s * 0.15, 0.05, 0.16, 0.09, 0.05, 0.14, g); } return [0.65, 0.255, 0.32]; },
  easteregg(g) { put(ball, 0x7ac8f0, 0, 0.45, 0, 0.34, 0.45, 0.34, g); for (const [y, c, r] of [[0.25, 0xffd23a, 0.305], [0.45, 0xff6aa0, 0.348], [0.65, 0x8ae06a, 0.305]]) put(tube, c, 0, y, 0, r, 0.07, r, g); return [0.5, 0.355, 0.4]; },
  heart(g) { for (const s of [-1, 1]) { put(ball, 0xf0204a, s * 0.19, 0.64, 0, 0.27, 0.27, 0.2, g); } const m = put(cone, 0xf0204a, 0, 0.3, 0, 0.42, 0.62, 0.2, g); m.rotation.x = Math.PI; return [0.6, 0.215, 0.44]; },
  leaf(g) { const m = put(ball, 0xd8601a, 0, 0.5, 0, 0.34, 0.46, 0.05, g); put(tube, 0x8a3a14, 0, 0.42, 0.03, 0.012, 0.9, 0.03, g); return [0.52, 0.07, 0.4]; },
  beachball(g) { const C = [0xff3a3a, 0xffffff, 0x2a8af0, 0xffffff, 0xffd23a, 0xffffff]; for (let i = 0; i < 6; i++) { const m = at(new T.Mesh(new T.SphereGeometry(0.46, 10, 20, (i * Math.PI) / 3, Math.PI / 3), M(C[i])), 0, 0.46, 0, g); m.castShadow = true; } return [0.48, 0.465, 0.44]; },
  fries(g) { box(0.46, 0.5, 0.24, 0.05, 0xd8202a, 0, 0.25, 0, g); for (let i = 0; i < 22; i++) { const m = box(0.055, 0.42 + 0.2 * rnd(i), 0.055, 0.012, 0xf6cf52, (rnd(i * 3) - 0.5) * 0.38, 0.56, (rnd(i * 7) - 0.5) * 0.16, g); m.rotation.z = (rnd(i * 5) - 0.5) * 0.3; } return [0.27, 0.125, 0.34]; },
  toast(g) { box(0.7, 0.62, 0.17, 0.08, 0xb87434, 0, 0.36, 0, g); box(0.76, 0.24, 0.17, 0.1, 0xb87434, 0, 0.66, 0, g); box(0.6, 0.52, 0.02, 0.06, 0xf2d79a, 0, 0.37, 0.085, g); box(0.64, 0.17, 0.02, 0.07, 0xf2d79a, 0, 0.65, 0.085, g); return [0.42, 0.1, 0.5]; },
  boat(g) { const f = (p, c) => { const e = new T.BufferGeometry(); e.setAttribute("position", new T.Float32BufferAttribute(p.flat(), 3)); e.computeVertexNormals(); const m = new T.Mesh(e, new T.MeshStandardMaterial({ color: c, side: T.DoubleSide, roughness: 0.9 })); m.castShadow = true; g.add(m); }; for (const s of [-1, 1]) { f([[-0.3, 0.02, s * 0.12], [0.3, 0.02, s * 0.12], [0.55, 0.42, s * 0.02], [-0.3, 0.02, s * 0.12], [0.55, 0.42, s * 0.02], [-0.55, 0.42, s * 0.02]], s > 0 ? 0xfafaf4 : 0xe4e4dc); f([[-0.26, 0.24, s * 0.05], [0.26, 0.24, s * 0.05], [0, 0.85, 0]], s > 0 ? 0xf4f4ee : 0xdcdcd4); } return [0.24, 0.13, 0.28]; },
};
export const THINGS = Object.keys(MAKE);

const TALL = ["reindeer", "xmastree", "elevator", "vending", "locker", "coffin", "statue", "snowman", "skeleton", "squid"];
const kinds = {},
  N = { v: 0 };
function face(kind) {
  const c = document.createElement("canvas");
  c.width = 360;
  c.height = 260;
  const map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  return { g: c.getContext("2d"), map };
}
function get(kind) {
  if (kinds[kind]) return kinds[kind];
  const model = new T.Group(),
    where = MAKE[kind](model),
    f = face(kind);
  const p = at(new T.Mesh(new T.PlaneGeometry(where[2], where[2] * 0.722), new T.MeshBasicMaterial({ map: f.map, transparent: true, depthWrite: false })), 0, where[0], where[1] + 0.012, model);
  p.renderOrder = 4;
  p.name = "face";
  return (kinds[kind] = { model, f, copies: [] });
}
function draw(f, eyes, t, talk) {
  const { g, map } = f;
  g.clearRect(0, 0, 360, 260);
  for (const k of [-1, 1]) {
    g.save();
    g.translate(180 + k * 82, 92);
    g.lineCap = g.lineJoin = "round";
    g.lineWidth = 14;
    g.strokeStyle = g.fillStyle = "#17121f";
    if (eyes && eyes != "calm" && SILLY_EYES[eyes]) {
      g.scale(0.82, 0.82);
      SILLY_EYES[eyes](g, k, { lx: 0, ly: 0, blink: 0, t });
    } else {
      const shut = t % 2.9 < 0.13;
      g.fillStyle = "#fff";
      g.beginPath();
      g.ellipse(0, 0, 52, shut ? 5 : 58, 0, 0, 7);
      g.fill();
      g.lineWidth = 8;
      g.stroke();
      if (!shut) {
        g.fillStyle = "#17121f";
        g.beginPath();
        g.arc(8 * Math.sin(t * 1.3), 4, 25, 0, 7);
        g.fill();
      }
    }
    g.restore();
  }
  g.strokeStyle = "#17121f";
  g.fillStyle = "#7a1f2e";
  g.lineWidth = 11;
  g.lineCap = "round";
  g.beginPath();
  if (eyes == "evil") {
    // a wide mouth full of teeth
    g.fillStyle = "#3a0710";
    g.moveTo(62, 166);
    g.quadraticCurveTo(180, 200, 298, 166);
    g.quadraticCurveTo(262, 254, 180, 254);
    g.quadraticCurveTo(98, 254, 62, 166);
    g.fill();
    g.stroke();
    g.fillStyle = "#fff6dc";
    for (let i = 0; i < 7; i++) {
      const x = 88 + i * 30.6,
        y = 173 + 11 * Math.sin((i / 6) * Math.PI);
      g.beginPath();
      g.moveTo(x - 13, y);
      g.lineTo(x + 13, y);
      g.lineTo(x, y + 32);
      g.fill();
    }
    g.beginPath();
  } else if (talk > 0.08) g.ellipse(180, 208, 40, 8 + 36 * talk, 0, 0, 7), g.fill();
  else g.arc(180, 176, 42, 0.35, Math.PI - 0.35);
  g.stroke();
  map.needsUpdate = true;
}
export function hideProps() {
  spots.forEach((q) => (q.visible = false));
  spot = 0;
  for (const k of Object.values(kinds)) k.copies.forEach((c) => (c.visible = false));
}
// where many of them stand: [x, y, z, turn, size] for number i of n
const FORM = {
  row: (i, n) => [(i - (n - 1) / 2) * Math.min(0.8, 2.2 / n), 0, 0, 0, 1],
  crowd(i, n) {
    const across = Math.max(3, Math.round(Math.sqrt(n * 1.3))),
      r = (i / across) | 0;
    return [((i % across) - (across - 1) / 2) * 0.5 + (rnd(i) - 0.5) * 0.24, 0, -r * 0.42 + (rnd(i * 7) - 0.5) * 0.2, (rnd(i * 3) - 0.5) * 1.1, 0.8 + 0.35 * rnd(i * 5)];
  },
  pile(i, n) {
    let layers = 1,
      held = 1;
    while (held < n) layers++, (held += layers * layers);
    let l = 0,
      left = i;
    while (left >= (layers - l) ** 2) left -= (layers - l) ** 2, l++;
    const w = layers - l;
    return [((left % w) - (w - 1) / 2) * 0.62 + (rnd(i) - 0.5) * 0.2, l * 0.6, (((left / w) | 0) - (w - 1) / 2) * 0.5, (rnd(i * 3) - 0.5) * 2.2, 1];
  },
};
// side = -1 when the camera looks from the other end of the room. Gives back how much room each group takes, for the camera.
const spots = [];
let spot = 0;
export function showProps(list, t, u, x0, side, speakOf) {
  return list.map((o, m) => {
    const kind = get(o.thing),
      n = clamp(Math.round(o.count || 1), 1, 60),
      room = { x0: Infinity, x1: -Infinity, top: 0, z: 0 },
      used = kind.copies.filter((c) => c.visible).length;
    if (o.face != null) draw(kind.f, o.face === true ? "calm" : o.face, t, o.talk ? speakOf(o.talk, t) : 0);
    for (let i = 0; i < n; i++) {
      let c = kind.copies[used + i];
      if (!c) {
        c = kind.model.clone();
        Z.add(c);
        kind.copies.push(c);
      }
      c.visible = true;
      c.getObjectByName("face").visible = o.face != null;
      const [a, b, d, ry, k] = (FORM[o.as] || FORM[n > 4 ? "crowd" : "row"])(i, n),
        size = (Array.isArray(o.size) ? o.size[0] + (o.size[1] - o.size[0]) * sm(0, 1, clamp(u / 1.1)) : o.size || 0.6),
        f = i * 1.7 + m;
      let x = (o.at?.[0] || 0) + a * size,
        y = (o.y || 0) + b * size,
        z = (o.at?.[1] || 0) + side * d * size,
        r = 0,
        tx = 0,
        turn = o.turn ?? ry;
      const go = o.move;
      if (go == "bounce") y += Math.abs(Math.sin(t * 7 + f)) * 0.3 * size;
      if (go == "float") y += 0.12 * Math.sin(t * 2.2 + f) + 0.25, (r = 0.12 * Math.sin(t * 1.7 + f));
      if (go == "spin") turn += t * 5;
      if (go == "shake") (x += 0.025 * Math.sin(t * 50 + f)), (r = 0.05 * Math.sin(t * 41 + f));
      if (go == "dance") (r = 0.22 * Math.sin(t * 8 + f)), (y += Math.abs(Math.sin(t * 8 + f)) * 0.1 * size);
      if (go == "fall") {
        const q = clamp((u - rnd(i * 11) * 0.7) / 0.5);
        y += (1 - q * q) * 3.4;
        if (q >= 1) y += 0.08 * Math.abs(Math.sin((u - rnd(i * 11) * 0.7 - 0.5) * 9)) * Math.exp(-(u - 0.5) * 2);
        turn += (1 - q) * 6;
      }
      if (go == "walk") (r = 0.12 * Math.sin(t * 11 + f)), (y += Math.abs(Math.sin(t * 11 + f)) * 0.05), (x += (o.from ?? -1.4) * (1 - sm(0, 1, clamp(u / 1.5))));
      if (go == "chase") (z -= side * 1.5 * (1 - clamp(u / 1.6))), (y += Math.abs(Math.sin(t * 12 + f)) * 0.14 * size), (tx = 0.12);
      const grow = go == "pop" ? Math.max(0.001, sm(rnd(i * 5) * 0.4, rnd(i * 5) * 0.4 + 0.2, u)) : 1;
      if (i < 12) {
        room.x0 = Math.min(room.x0, x0 + x - size * 0.5);
        room.x1 = Math.max(room.x1, x0 + x + size * 0.5);
        room.top = Math.max(room.top, (o.y || 0) + b * size + size * (TALL.includes(o.thing) ? 1.55 : 1.08));
        room.low = Math.min(room.low ?? 99, (o.y || 0) + b * size);
        room.z = i ? room.z : z;
      }
      c.position.set(x0 + x, y, z);
      c.rotation.set(tx, (side < 0 ? Math.PI : 0) + turn, r);
      c.scale.setScalar(size * k * grow);
      const high = y;
      if (i < 12 && high < 0.9 && !(o.y > 0)) {
        // the soft dark spot where it touches the ground
        const q = (spots[spot] ||= blob(0, 0, 1, 1, Z));
        spot++;
        q.visible = true;
        q.position.set(x0 + x, 0.014, z);
        const w = size * k * grow * 1.55 * (1 - 0.5 * clamp(high));
        q.scale.set(w, w * 0.8, 1);
      }
    }
    return room;
  });
}
