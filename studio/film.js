// Films one story. studio/stage.js gives: SHOTS (when, where the camera is) and pose(shot, t, u, k) that puts everything in its place.
import { render } from "./post.js";
import { T, W, H, gl, sc, cam, LINES, clamp, sm, mix, back } from "./core.js";
export function run(story) {
const END = window.LENGTH;
const SHOTS = story.SHOTS.map((s) => {
  const l = LINES[s.on ?? s.after], w = s.word && l.words.filter(([q]) => q.toLowerCase().replace(/[^a-z']/g, "") == s.word)[(s.nth || 1) - 1];
  if (s.word && !w) throw new Error(`line ${s.on} does not say ${s.word}`);
  return { ...s, start: Math.max(0, (w ? w[1] - 0.06 : s.after != null ? l.end : s.on ? l.start - 0.12 : 0) + (s.at || 0)) };
});
SHOTS.forEach((s, i) => { s.end = SHOTS[i + 1]?.start ?? END; if (s.end <= s.start) throw new Error(`shot ${i} starts after the next one`); });
window.CUTS = SHOTS.map((s) => [s.start, s.end]);
window.SOUNDS = SHOTS.flatMap((s) => (s.sfx || []).map((q) => (Array.isArray(q) ? [q[0], s.start + q[1], q[2] ?? 1] : [q, s.start, 1])));
window.MOODS = SHOTS.map((s) => [s.start, s.end, s.mood || "still"]);
const out = document.createElement("canvas");
out.width = W; out.height = H;
const g = out.getContext("2d"), small = document.createElement("canvas");
small.width = W / 6; small.height = H / 6;
const sg = small.getContext("2d");
// captions: one word at a time, big and white, it jumps in
const CAPS = LINES.flatMap((l) => l.words.map((w, i) => ({ w: w[0].toLowerCase().replace(/[,.]$/, ""), a: w[1] - 0.03, b: l.words[i + 1] ? l.words[i + 1][1] - 0.03 : l.end + 0.1 })));
function captions(t, y) {
  const c = CAPS.find((q) => t >= q.a && t < q.b);
  if (!c) return;
  const fs = c.w.length > 9 ? 104 : 124, z = 0.8 + 0.2 * back(c.a, c.a + 0.12, t);
  g.save(); g.translate(W / 2, y); g.scale(z, z); g.font = `900 ${fs}px Montserrat`; g.textBaseline = "middle"; g.textAlign = "center"; g.lineJoin = "round";
  g.lineWidth = fs * 0.2; g.strokeStyle = "#0a0a14"; g.strokeText(c.w, 0, 0); g.fillStyle = "#fff"; g.fillText(c.w, 0, 0); g.restore();
}
const val = (a, k) => (Array.isArray(a[0]) ? a[0].map((x, i) => mix(x, a[1][i], k)) : a);
window.draw = (t) => {
  let i = 0;
  while (i + 1 < SHOTS.length && t >= SHOTS[i + 1].start) i++;
  const s = SHOTS[i], u = t - s.start, d = s.end - s.start, k = clamp(u / d), e = 0.55 * k + 0.45 * sm(0, 1, k);
  let from = val(s.from, e), look = val(s.look, e);
  const o = story.pose(s, t, u, e, d) || {};
  if (o.look) look = o.look;
  if (o.from) from = o.from;
  const j = (o.shake || 0) * 0.12 * (o.size || 1) + 0.006 * (o.size || 1), f = o.shake ? 31 : 1.1;
  cam.fov = Array.isArray(s.fov) ? mix(...s.fov, e) : s.fov || 50; cam.near = o.near || 0.3; cam.far = o.far || 260;
  cam.position.set(from[0] + j * Math.sin(t * f), from[1] + j * Math.sin(t * f * 1.3 + 1), from[2]);
  cam.up.set(Math.sin(s.roll || 0), Math.cos(s.roll || 0), 0); cam.lookAt(...look); cam.updateProjectionMatrix(); story.before?.(cam, look);
  render();
  g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
  g.drawImage(gl.domElement, 0, 0, W, H);
  if (o.gray) { g.globalCompositeOperation = "saturation"; g.globalAlpha = o.gray; g.fillStyle = "#777"; g.fillRect(0, 0, W, H); g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; }
  if (o.over) o.over(g, W, H);
  const black = Math.max(i ? 0 : 1 - sm(0, 0.35, t), sm(END - 0.5, END, t), s.fade ? 1 - sm(0, s.fade, u) : 0, s.out ? sm(d - s.out, d, u) : 0);
  if (black) { g.fillStyle = `rgba(4,0,12,${black})`; g.fillRect(0, 0, W, H); }
  if (!window.QUIET) captions(t, s.y || 1330);
  return out.toDataURL("image/jpeg", 0.93);
};
window.GL = gl; window.ready = document.fonts.load("900 90px Montserrat").then(() => 1);
}
