// Everyone in the show. One builder, different size, clothes and hair. OWNER RULE: these characters are our own.
import { T, sc, M, rb, at, cv, clamp, mixc } from "./core.js";
export const COL = {
  narrator: "#ffd45e", cliff: "#ff5a6e", tank: "#ffcf8a", mayor: "#8fb8ff", pearl: "#d8b4ff", doyle: "#7fd0ff", mei: "#5fe0cf", rosa: "#ff8f7a",
  pip: "#9be86a", nettle: "#8fe8a8", gus: "#ffb84d", howard: "#d8a878", linda: "#f3e6c4", greg: "#bfeaff", doug: "#a8dc8a",
};
// ---------- silly faces (OWNER RULE: the faces do the joke)
const starPath = (g, r) => {
  g.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + (i * Math.PI) / 5,
      q = i % 2 ? r * 0.46 : r;
    g[i ? "lineTo" : "moveTo"](Math.cos(a) * q, Math.sin(a) * q);
  }
  g.closePath();
};
export const SILLY_EYES = {
  dot(g, s, f) {
    g.beginPath();
    g.ellipse(f.lx * 16, f.ly * 14, 19, 34 * Math.max(1 - f.blink, 0.1), 0, 0, 7);
    g.fill();
    g.fillStyle = "#fff";
    g.beginPath();
    g.ellipse(f.lx * 16 - 5, f.ly * 14 - 14, 6, 9, 0, 0, 7);
    g.fill();
  },
  star(g, s, f) {
    g.rotate(0.12 * Math.sin(f.t * 9 + s));
    const z = 1 + 0.12 * Math.sin(f.t * 12);
    g.scale(z, z);
    starPath(g, 74);
    g.lineWidth = 16;
    g.stroke();
    g.fillStyle = "#ffd62e";
    g.fill();
    starPath(g, 34);
    g.fillStyle = "#fff6c4";
    g.fill();
  },
  happy(g) {
    g.beginPath();
    g.arc(0, 26, 44, Math.PI * 1.12, Math.PI * 1.88);
    g.stroke();
  },
  flat(g) {
    g.beginPath();
    g.moveTo(-40, 0);
    g.lineTo(40, 0);
    g.stroke();
  },
  shut(g, s) {
    g.beginPath();
    g.moveTo(s * 36, -30);
    g.lineTo(-s * 28, 0);
    g.lineTo(s * 36, 30);
    g.stroke();
  },
  huge(g, s, f) {
    g.fillStyle = "#fff";
    g.lineWidth = 11;
    g.beginPath();
    g.ellipse(0, -4, 90, 104, 0, 0, 7);
    g.fill();
    g.stroke();
    g.fillStyle = "#140b10";
    g.beginPath();
    g.arc(f.lx * 40 + 3 * Math.sin(f.t * 47 + s), f.ly * 44 - 4 + 3 * Math.cos(f.t * 41), 15, 0, 7);
    g.fill();
  },
  // thumbnails: the thing is awake, and it saw you
  evil(g, s) {
    g.shadowColor = "#ff2a1a";
    g.shadowBlur = 38;
    g.fillStyle = "#ffe23a";
    g.beginPath();
    g.moveTo(-s * 78, -20);
    g.quadraticCurveTo(-s * 30, 62, s * 62, 34);
    g.quadraticCurveTo(s * 98, 0, s * 84, -66);
    g.closePath();
    g.fill();
    g.fill();
    g.shadowBlur = 0;
    g.fillStyle = "#c4100c";
    g.beginPath();
    g.ellipse(s * 14, 6, 12, 27, 0, 0, 7);
    g.fill();
  },
  dizzy(g, s, f) {
    g.rotate(f.t * 7 * s);
    g.lineWidth = 12;
    g.beginPath();
    for (let i = 0; i < 60; i++) g.lineTo(Math.cos(i * 0.3) * i * 1.0, Math.sin(i * 0.3) * i * 1.0);
    g.stroke();
  },
};
const hole = (g, x, y, w, h) => {
  g.fillStyle = "#3b0c18";
  g.beginPath();
  g.ellipse(x, y, w, h, 0, 0, 7);
  g.fill();
  g.save();
  g.clip();
  g.fillStyle = "#e2505f";
  g.beginPath();
  g.ellipse(x, y + h * 0.75, w * 0.8, h * 0.55, 0, 0, 7);
  g.fill();
  g.restore();
};
export const SILLY_MOUTH = {
  o: (g, x, y, m) => hole(g, x, y + 8, 27 + 13 * m, 32 + 30 * m),
  scream: (g, x, y, m, f) => hole(g, x, y + 10, 84 + 6 * Math.sin(f.t * 31), 74 + 16 * m),
  grin(g, x, y, m) {
    const h = 54 + 26 * m;
    g.beginPath();
    g.moveTo(x - 88, y - 26);
    g.quadraticCurveTo(x, y - 12, x + 88, y - 26);
    g.quadraticCurveTo(x + 70, y + h, x, y + h);
    g.quadraticCurveTo(x - 70, y + h, x - 88, y - 26);
    g.closePath();
    g.fillStyle = "#3b0c18";
    g.fill();
    g.save();
    g.clip();
    g.fillStyle = "#fff";
    g.fillRect(x - 90, y - 30, 180, 32);
    g.fillStyle = "#e2505f";
    g.beginPath();
    g.ellipse(x, y + h, 54, 34, 0, 0, 7);
    g.fill();
    g.restore();
  },
  wave(g, x, y, m, f) {
    if (m > 0.1) return hole(g, x, y + 6, 44, 10 + 26 * m);
    g.strokeStyle = "#4a1626";
    g.lineWidth = 12;
    g.lineCap = "round";
    g.beginPath();
    for (let i = -48; i <= 48; i += 6) g.lineTo(x + i, y + 8 * Math.sin(i * 0.16 + f.t * 14));
    g.stroke();
  },
};
export function face(k, f) {
  const g = k.g,
    o = k.o;
  g.clearRect(0, 0, 512, 460);
  const op = 1 - f.blink,
    ex = 88;
  const silly = f.eyes && SILLY_EYES[f.eyes];
  if (silly) {
    for (const s of [-1, 1]) {
      const x = 256 + s * 98.5;
      g.save();
      g.translate(x, 205);
      g.strokeStyle = g.fillStyle = "#140b10";
      g.lineWidth = 17;
      g.lineCap = g.lineJoin = "round";
      silly(g, s, f);
      g.restore();
      g.save();
      g.translate(x, 86 - 22 * f.wide - f.up * 12);
      g.rotate(s * (f.worry * 0.4 - f.angry * 0.4));
      g.fillStyle = o.brow;
      g.beginPath();
      g.roundRect(-44, -11, 88, 22, 11);
      g.fill();
      g.restore();
    }
  } else {
  for (const s of [-1, 1]) {
    const x = 256 + s * ex * 1.12,
      y = 205,
      w = 50 * (1 + 0.12 * f.wide),
      h = 66 * (1 + 0.2 * f.wide) * Math.max(op, 0.06);
    g.fillStyle = "#fff";
    g.strokeStyle = "rgba(35,20,25,.9)";
    g.lineWidth = 7;
    g.beginPath();
    g.ellipse(x, y, w, h, 0, 0, 7);
    g.fill();
    g.save();
    g.clip();
    const px = x + f.lx * 20,
      py = y + f.ly * 22,
      pr = 33 * (1 - 0.3 * f.wide);
    g.fillStyle = f.glow > 0.02 ? `rgb(${mixc(o.iris, [255, 205, 60], f.glow)})` : o.iris;
    g.beginPath();
    g.arc(px, py, pr + 3 + 4 * (f.glow || 0), 0, 7);
    g.fill();
    g.fillStyle = f.glow > 0.02 ? `rgb(${mixc("#120d14", [190, 110, 0], f.glow * 0.8)})` : "#120d14";
    g.beginPath();
    g.arc(px, py, pr * 0.66, 0, 7);
    g.fill();
    g.fillStyle = "#fff";
    g.beginPath();
    g.arc(px - 10, py - 13, 9, 0, 7);
    g.arc(px + 9, py + 10, 4, 0, 7);
    g.fill();
    g.fillStyle = o.lid;
    g.fillRect(x - 70, y - 90, 140, 24 + (o.heavy || 18) * (1 - f.wide));
    g.restore();
    g.lineWidth = 9;
    g.beginPath();
    g.ellipse(x, y, w, h, 0, Math.PI * 1.05, Math.PI * 1.95);
    g.stroke();
    g.save();
    g.translate(x, y - 100 - 14 * f.wide - f.up * 10);
    g.rotate(s * (f.worry * 0.32 - f.angry * 0.3));
    g.fillStyle = o.brow;
    g.beginPath();
    g.roundRect(-46, -11, 92, 22, 11);
    g.fill();
    g.restore();
  }
  if (o.lash) {
    g.strokeStyle = "#1a1012";
    g.lineWidth = 9;
    g.lineCap = "round";
    for (const s of [-1, 1])
      for (const q of [0, 1]) {
        const x = 256 + s * 98.5,
          a = s > 0 ? -0.28 - q * 0.38 : Math.PI + 0.28 + q * 0.38,
          y = 205;
        if (op > 0.4) {
          g.beginPath();
          g.moveTo(x + Math.cos(a) * 50, y + Math.sin(a) * 66);
          g.lineTo(x + Math.cos(a) * 70, y + Math.sin(a) * 88);
          g.stroke();
        }
      }
  }
  }
  const mx = 256 + f.lx * 4,
    my = 352,
    o1 = clamp(f.mouth);
  if (o.beard) {
    g.fillStyle = o.beard;
    g.beginPath();
    g.moveTo(-5, 215);
    g.lineTo(34, 225);
    g.quadraticCurveTo(60, 318, 150, 322);
    g.quadraticCurveTo(200, 286, 256, 300);
    g.quadraticCurveTo(312, 286, 362, 322);
    g.quadraticCurveTo(452, 318, 478, 225);
    g.lineTo(517, 215);
    g.lineTo(517, 465);
    g.lineTo(-5, 465);
    g.closePath();
    g.fill();
    const big = f.mouthShape && f.mouthShape != "o" ? 40 : 0;
    g.fillStyle = "#" + new T.Color(o.skin).getHexString();
    g.beginPath();
    if (f.mouthShape == "o") g.ellipse(mx, my + 8, 62 + 13 * o1, 58 + 30 * o1, 0, 0, 7);
    else g.roundRect(mx - 66 - big * 0.6, my - 26 - big, 132 + big * 1.2, 58 + 20 * o1 + big * 1.6, 28);
    g.fill();
  }
  const dark = (fn) => ((g.fillStyle = o.hairy), g.beginPath(), fn(), g.closePath(), g.fill());
  if (o.goatee) {
    const low = my + (f.mouthShape == "scream" ? 104 : f.mouthShape ? 72 : 24 + 40 * o1);
    dark(() => (g.moveTo(mx - 34, low), g.quadraticCurveTo(mx, low + 12, mx + 34, low), g.lineTo(mx + 20, low + 32), g.lineTo(mx, low + 42), g.lineTo(mx - 20, low + 32)));
  }
  if (o.stache)
    for (const s of [-1, 1]) dark(() => (g.moveTo(mx + s * 5, my - 52), g.quadraticCurveTo(mx + s * 56, my - 64 - o.stache * 8, mx + s * (92 + o.stache * 14), my - 36), g.quadraticCurveTo(mx + s * 56, my - 42 + o.stache * 16, mx + s * 6, my - 34 + o.stache * 8)));
  if (f.mouthShape) SILLY_MOUTH[f.mouthShape](g, mx, my, o1, f);
  else if (o1 > 0.08) {
    const w = 44 + 22 * o1 - 14 * f.round,
      h = 10 + 44 * o1;
    g.fillStyle = "#4a1020";
    g.beginPath();
    g.roundRect(mx - w, my - h * 0.45, w * 2, h * 1.15, Math.min(w, h * 0.55));
    g.fill();
    g.save();
    g.clip();
    g.fillStyle = "#fff";
    g.fillRect(mx - w, my - h * 0.45, w * 2, h * 0.26);
    g.fillStyle = "#e2607a";
    g.beginPath();
    g.ellipse(mx, my + h * 0.72, w * 0.7, h * 0.4, 0, 0, 7);
    g.fill();
    g.restore();
  } else {
    g.strokeStyle = "#5a2030";
    g.lineWidth = 11;
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(mx - 36, my - 6 * f.smile + (f.smile < 0 ? 6 : 0));
    g.quadraticCurveTo(mx, my + 30 * f.smile, mx + 36, my - 6 * f.smile + (f.smile < 0 ? 6 : 0));
    g.stroke();
  }
  if (o.fangs) {
    // two little fangs in every mouth he makes
    const [y, dx, h] = f.mouthShape == "scream" ? [my - 58, 40, 40] : f.mouthShape == "grin" ? [my + 2, 46, 30] : f.mouthShape == "o" ? [my - 20, 13, 22] : f.mouthShape ? [my + 2, 20, 18]
      : o1 > 0.08 ? [my - (10 + 44 * o1) * 0.45, 24 + 9 * o1, 20 + 10 * o1] : [my + 11 * f.smile, 20, 20];
    g.fillStyle = "#fff";
    g.strokeStyle = "rgba(60,12,24,.5)";
    g.lineWidth = 3;
    for (const s of [-1, 1]) {
      g.beginPath();
      g.moveTo(mx + s * dx - 9, y);
      g.lineTo(mx + s * dx + 9, y);
      g.lineTo(mx + s * dx, y + h);
      g.closePath();
      g.fill();
      g.stroke();
    }
  }
  if (f.tears)
    for (const s of [-1, 1])
      for (let i = 0; i < 4; i++) {
        const q = (f.t * 1.6 + i / 4) % 1;
        g.fillStyle = `rgba(110,190,255,${0.9 - q * 0.5})`;
        g.beginPath();
        g.ellipse(256 + s * (112 + q * 26), 262 + q * 190, 15, 24, 0, 0, 7);
        g.fill();
      }
  if (f.sweat) {
    const q = (f.t * 0.9) % 1;
    g.fillStyle = "rgba(120,200,255,.95)";
    g.beginPath();
    g.moveTo(468, 40 + q * 90);
    g.quadraticCurveTo(504, 108 + q * 90, 468, 116 + q * 90);
    g.quadraticCurveTo(432, 108 + q * 90, 468, 40 + q * 90);
    g.fill();
  }
  g.fillStyle = o.blush;
  for (const s of [-1, 1]) {
    g.beginPath();
    g.ellipse(256 + s * 170, 300, 34, 20, 0, 0, 7);
    g.fill();
  }
  if (o.glasses) {
    g.strokeStyle = "#20242f";
    g.lineWidth = 15;
    for (const s of [-1, 1]) {
      g.beginPath();
      g.roundRect(256 + s * 100 - 74, 122, 148, 160, 46);
      g.stroke();
      g.fillStyle = "rgba(190,225,255,.10)";
      g.fill();
    }
    g.beginPath();
    g.moveTo(230, 196);
    g.lineTo(282, 196);
    g.stroke();
  }
  k.ft.needsUpdate = true;
}
