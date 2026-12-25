// Smooths jagged edges after the picture is drawn. Much faster than letting the renderer do it on a computer with no graphics card.
import { T, gl } from "./core.js";
import { FXAAShader } from "three/examples/jsm/shaders/FXAAShader.js";
const { width: w, height: h } = gl.domElement;
const picture = new T.FramebufferTexture(w, h);
picture.minFilter = picture.magFilter = T.LinearFilter;
const material = new T.ShaderMaterial({
  ...FXAAShader,
  uniforms: T.UniformsUtils.clone(FXAAShader.uniforms),
  depthTest: false,
  depthWrite: false,
  toneMapped: false,
});
material.uniforms.tDiffuse.value = picture;
material.uniforms.resolution.value.set(1 / w, 1 / h);
const sheet = new T.Mesh(new T.PlaneGeometry(2, 2), material);
sheet.frustumCulled = false;
const flat = new T.Scene().add(sheet),
  flatCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
export function smooth() {
  gl.copyFramebufferToTexture(picture);
  gl.render(flat, flatCam);
}
