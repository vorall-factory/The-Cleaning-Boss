// After the picture is drawn: soft shadows in the corners, a glow around lights, film colors, smooth edges.
import { T, gl, sc, cam } from "./core.js";
import { smooth } from "./smooth.js";
const w = gl.domElement.width, h = gl.domElement.height, hf = { type: T.HalfFloatType };
const full = new T.WebGLRenderTarget(w, h, { ...hf, depthTexture: new T.DepthTexture(w, h, T.UnsignedIntType) });
const ao = new T.WebGLRenderTarget((w / 3) | 0, (h / 3) | 0), a2 = new T.WebGLRenderTarget((w / 3) | 0, (h / 3) | 0), g1 = new T.WebGLRenderTarget(w >> 2, h >> 2, hf), g2 = new T.WebGLRenderTarget(w >> 2, h >> 2, hf);
const vs = "varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }";
const pass = (fs, u) => new T.ShaderMaterial({ vertexShader: vs, fragmentShader: "varying vec2 v;" + fs, uniforms: Object.fromEntries(Object.entries(u).map(([k, x]) => [k, { value: x }])), depthTest: false, depthWrite: false, toneMapped: false });
const quad = new T.Mesh(new T.PlaneGeometry(2, 2)), qs = new T.Scene().add(quad), qc = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false;
const run = (m, to) => { quad.material = m; gl.setRenderTarget(to); gl.render(qs, qc); };
const D = "uniform sampler2D d; uniform float n, f; float z(vec2 p){ float q = texture2D(d, p).x * 2. - 1.; return 2. * n * f / (f + n - q * (f - n)); }";
const AO = pass(D + `uniform vec2 px; uniform float k; float r(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main(){ float c = z(v); if (c > 70.) { gl_FragColor = vec4(1.); return; }
  float a = 6.283 * r(floor(gl_FragCoord.xy) + .5), R = clamp(k * .55 / c, .004, .16), o = 0.; vec2 as = vec2(px.x / px.y, 1.);
  for (int i = 0; i < 8; i++) { float t = float(i) + .5, l = sqrt(t / 8.) * R, b = a + t * 2.4; vec2 q = vec2(cos(b), sin(b)) * l * as; float e = c - z(v + q), e2 = c - z(v - q); float s = e + e2; o += smoothstep(.015, .16, s) * (1. - smoothstep(.5, 1.3, s)); }
  gl_FragColor = vec4(vec3(1. - o / 8.), 1.); }`, { d: full.depthTexture, n: 0.1, f: 100, px: new T.Vector2(1 / w, 1 / h), k: 1 });
AO.uniforms.px.value.set(h, w);
const BL = pass(`uniform sampler2D a; uniform vec2 s; void main(){ vec4 c = vec4(0.); float t = 0.; for (int i = -4; i <= 4; i++) { float k = exp(-float(i * i) / 9.); c += texture2D(a, v + s * float(i)) * k; t += k; } gl_FragColor = c / t; }`, { a: null, s: new T.Vector2() });
const BR = pass(`uniform sampler2D a; void main(){ vec3 c = texture2D(a, v).rgb; float m = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(min(c, vec3(9.)) * smoothstep(1.25, 2.6, m), 1.); }`, { a: full.texture });
const FI = pass(`uniform sampler2D a, o, b; uniform float ex, warm;
vec3 agx(vec3 c){ const mat3 A = mat3(.842479062253094, .0423282422610123, .0423756549057051, .0784335999999992, .878468636469772, .0784336, .0792237451477643, .0791661274605434, .879142973793104); const mat3 B = mat3(1.19687900512017, -.0528968517574562, -.0529716355144438, -.0980208811401368, 1.15190312990417, -.0980434501171241, -.0990297440797205, -.0989611768448433, 1.15107367264116);
  c = A * c; c = clamp((log2(max(c, 1e-6)) + 12.47393) / 16.5, 0., 1.); vec3 x2 = c * c, x4 = x2 * x2; c = 15.5 * x4 * x2 - 40.14 * x4 * c + 31.96 * x4 - 6.868 * x2 * c + .4298 * x2 + .1191 * c - .00232; float l = dot(c, vec3(.2126, .7152, .0722)); c = pow(max(c, 0.), vec3(1.34)) * 1.1; l = dot(c, vec3(.2126, .7152, .0722)); c = l + 1.32 * (c - l); return B * c; }
void main(){ vec3 c = texture2D(a, v).rgb; float q = texture2D(o, v).r; c *= mix(vec3(.30, .32, .42), vec3(1.), q); c += texture2D(b, v).rgb * .5; c = agx(c * ex); c *= mix(vec3(1.), vec3(1.035, 1., .955), warm); vec2 p = v - .5; c *= 1. - .32 * dot(p, p); gl_FragColor = vec4(clamp(c, 0., 1.), 1.); }`, { a: full.texture, o: a2.texture, b: g1.texture, ex: 1, warm: 1 });
export const grade = { exposure: 1, warm: 1 };
export function render() {
  const t = gl.toneMapping; gl.toneMapping = T.NoToneMapping; gl.setRenderTarget(full); gl.render(sc, cam); window.INFO = [gl.info.render.calls, gl.info.render.triangles];
  AO.uniforms.n.value = cam.near; AO.uniforms.f.value = cam.far; AO.uniforms.k.value = 0.5 / Math.tan((cam.fov * Math.PI) / 360); run(AO, ao);
  BL.uniforms.a.value = ao.texture; BL.uniforms.s.value.set(3 / w, 0); run(BL, a2); BL.uniforms.a.value = a2.texture; BL.uniforms.s.value.set(0, 3 / h); run(BL, ao); FI.uniforms.o.value = ao.texture;
  run(BR, g1); for (const r of [1, 2.4]) { BL.uniforms.a.value = g1.texture; BL.uniforms.s.value.set((4 * r) / w, 0); run(BL, g2); BL.uniforms.a.value = g2.texture; BL.uniforms.s.value.set(0, (4 * r) / h); run(BL, g1); }
  FI.uniforms.ex.value = grade.exposure; FI.uniforms.warm.value = grade.warm; run(FI, null); gl.toneMapping = t; smooth();
}
window.FULL = full; window.SC = sc; window.CAM = cam; window.MBM = T.MeshBasicMaterial;
