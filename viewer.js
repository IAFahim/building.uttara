const canvas = document.querySelector('#model');
const viewport = document.querySelector('#viewport');
const help = document.querySelector('#controls-help');
const live = document.querySelector('#live');
const poster = document.querySelector('#poster');
const label = document.querySelector('#angle-label');
const controls = Array.from(document.querySelectorAll('[data-view]'));
const zoomBar = document.querySelector('.zoom');
const views = {
  street: {label: 'Street', target: [6.04, 7.23, -1.2], turn: .46, tilt: -.16, radius: 24.8},
  gate: {label: 'Gate detail', target: [7.37, 2.04, -1.43], turn: .64, tilt: -.046, radius: 15.0, portraitFit: 1.02},
  orbit: {label: 'Orbit', target: [6.04, 6.48, -6.6], turn: .72, tilt: .43, radius: 33.5},
};
let camera = {...views.street};
let active = 'street';
let queued = 0;
let render = null;
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));

function schedule() {
  if (render && !queued) queued = requestAnimationFrame(() => { queued = 0; render?.(); });
}
function select(key, announce = true) {
  camera = {...views[key]};
  active = key;
  for (const button of controls) button.setAttribute('aria-pressed', String(button.dataset.view === key));
  label.textContent = camera.label;
  if (announce) live.textContent = camera.label + ' view';
  schedule();
}
function freeCamera() {
  if (active === null) return;
  active = null;
  for (const button of controls) button.setAttribute('aria-pressed', 'false');
  label.textContent = 'Free view';
  live.textContent = 'Free view';
}
function rotate(x, y) {
  freeCamera();
  camera.turn += x;
  camera.tilt = clamp(camera.tilt + y, -.34, 1.47);
  schedule();
}
function zoom(factor, announce = false) {
  camera.radius = clamp(camera.radius * factor, 5.5, 88);
  if (announce) live.textContent = (factor < 1 ? 'Zoomed in' : 'Zoomed out');
  schedule();
}

function bindInput() {
  const fingers = new Map();
  let pinched = false;
  for (const button of controls) button.addEventListener('click', () => select(button.dataset.view));
  for (const button of zoomBar.querySelectorAll('button')) button.addEventListener('click', () => zoom(button.dataset.zoom === 'in' ? .85 : 1.18, true));
  canvas.addEventListener('pointerdown', e => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    fingers.set(e.pointerId, [e.clientX, e.clientY]);
    if (fingers.size >= 2) pinched = true;
    canvas.setPointerCapture(e.pointerId);
  });
  const clear = e => {
    fingers.delete(e.pointerId);
    if (!fingers.size) pinched = false;
  };
  for (const type of ['pointerup','pointercancel','lostpointercapture']) canvas.addEventListener(type, clear);
  canvas.addEventListener('pointermove', e => {
    const before = fingers.get(e.pointerId);
    if (!before) return;
    const at = [e.clientX, e.clientY];
    fingers.set(e.pointerId, at);
    if (fingers.size === 1 && !pinched) {
      const dx = at[0] - before[0], dy = at[1] - before[1];
      if (dx || dy) rotate(-dx * .008, dy * .007);
    } else if (fingers.size === 2) {
      const other = Array.from(fingers).find(([id]) => id !== e.pointerId)[1];
      const oldDistance = Math.hypot(other[0] - before[0], other[1] - before[1]);
      const distance = Math.hypot(other[0] - at[0], other[1] - at[1]);
      if (oldDistance > 8 && distance > 8) zoom(oldDistance / distance);
    }
  });
  canvas.addEventListener('wheel', e => {
    if (document.activeElement !== canvas || e.ctrlKey) return;
    e.preventDefault();
    zoom(Math.exp(clamp(e.deltaY * (e.deltaMode === 1 ? .035 : .002), -.42, .42)));
  }, {passive: false});
  canvas.addEventListener('keydown', e => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    switch (e.key) {
      case 'ArrowLeft': rotate(.13, 0); break;
      case 'ArrowRight': rotate(-.13, 0); break;
      case 'ArrowUp': rotate(0, -.11); break;
      case 'ArrowDown': rotate(0, .11); break;
      case '+': case '=': zoom(.86, true); break;
      case '-': case '_': zoom(1.16, true); break;
      case 'Home': select('street'); break;
      default: return;
    }
    e.preventDefault();
  });
}

function parseGlb(bytes) {
  const view = new DataView(bytes);
  const expect = ok => { if (!ok) throw new Error('Unsupported building model'); };
  expect(bytes.byteLength >= 28 && view.getUint32(0, true) === 0x46546c67 && view.getUint32(4, true) === 2 && view.getUint32(8, true) === bytes.byteLength);
  const jsonLength = view.getUint32(12, true);
  const binHeader = 20 + jsonLength;
  expect(binHeader + 8 <= bytes.byteLength && view.getUint32(16, true) === 0x4e4f534a && view.getUint32(binHeader + 4, true) === 0x004e4942);
  const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, jsonLength)));
  const binStart = binHeader + 8;
  const binLength = view.getUint32(binHeader, true);
  expect(binStart + binLength === bytes.byteLength && doc.buffers.length === 1 && !doc.buffers[0].uri && !doc.extensionsRequired?.length);
  const get = (id, kind, allowed) => {
    const a = doc.accessors[id];
    const v = doc.bufferViews[a.bufferView];
    expect(a.type === kind && allowed.includes(a.componentType) && v.buffer === 0 && !v.byteStride && !a.sparse);
    const C = {5123: Uint16Array,5125: Uint32Array,5126: Float32Array}[a.componentType];
    const local = a.byteOffset || 0;
    const offset = (v.byteOffset || 0) + local;
    const len = a.count * (kind === 'VEC3' ? 3 : 1);
    expect(local >= 0 && offset >= 0 && local + len * C.BYTES_PER_ELEMENT <= v.byteLength && offset + len * C.BYTES_PER_ELEMENT <= binLength);
    return new C(bytes, binStart + offset, len);
  };
  const meshes = [];
  let vertices = 0, indexCount = 0;
  for (const id of doc.scenes[doc.scene ?? 0].nodes) {
    const node = doc.nodes[id];
    expect(!node.matrix && !node.scale && !node.rotation && !node.children?.length);
    const translation = node.translation || [0,0,0];
    for (const p of doc.meshes[node.mesh].primitives) {
      expect(p.mode === undefined || p.mode === 4);
      const pos = get(p.attributes.POSITION, 'VEC3', [5126]);
      const norm = get(p.attributes.NORMAL, 'VEC3', [5126]);
      const inds = get(p.indices, 'SCALAR', [5123,5125]);
      const color = doc.materials[p.material].pbrMetallicRoughness.baseColorFactor;
      expect(pos.length === norm.length && inds.length % 3 === 0 && color[3] === 1 && translation.every(Number.isFinite));
      meshes.push({pos,norm,inds,color,translation});
      vertices += pos.length / 3;
      indexCount += inds.length;
    }
  }
  expect(vertices > 0 && indexCount > 0 && vertices <= 1000000 && indexCount <= 3000000);
  const data = new Float32Array(vertices * 9);
  const indices = vertices <= 65536 ? new Uint16Array(indexCount) : new Uint32Array(indexCount);
  let vertex = 0, index = 0;
  for (const {pos,norm,inds,color,translation} of meshes) {
    for (const i of inds) {
      expect(i < pos.length / 3);
      indices[index++] = vertex + i;
    }
    for (let i = 0; i < pos.length; i += 3, vertex++) {
      const j = vertex * 9;
      data[j] = pos[i] + translation[0]; data[j+1] = pos[i+1] + translation[1]; data[j+2] = pos[i+2] + translation[2];
      data[j+3] = norm[i]; data[j+4] = norm[i+1]; data[j+5] = norm[i+2];
      data[j+6] = color[0]; data[j+7] = color[1]; data[j+8] = color[2];
    }
  }
  return {data,indices};
}

function scene(gl, {data,indices}) {
  const vert = `#version 300 es
  precision highp float;
  layout(location=0) in vec3 position;
  layout(location=1) in vec3 normal;
  layout(location=2) in vec3 color;
  uniform vec3 eye, right, up, forward;
  uniform vec2 fov;
  out vec3 vNormal, vColor, vPosition;
  void main() {
    vec3 delta = position-eye;
    float depth = dot(delta,forward);
    gl_Position=vec4(dot(delta,right)*fov.x,dot(delta,up)*fov.y,depth*1.002-0.36,depth);
    vNormal=normal; vColor=color; vPosition=position;
  }`;
  const frag = `#version 300 es
  precision highp float;
  in vec3 vNormal, vColor, vPosition;
  out vec4 outColor;
  void main() {
    vec3 n=normalize(vNormal);
    vec3 sun=normalize(vec3(-.65,1.3,1.0));
    float direct=max(dot(n,sun),0.);
    float sky=max(n.y,0.);
    float shade=.52+.50*direct+.12*sky;
    vec3 tinted=vColor*shade*mix(vec3(.86,.95,1.04),vec3(1.08,1.03,.94),direct);
    float indoor = smoothstep(.20,.75,-vPosition.z) * (1. - smoothstep(2.75,2.96,vPosition.y));
    indoor *= smoothstep(.20,.36,vPosition.x) * (1. - smoothstep(11.70,11.86,vPosition.x));
    tinted *= 1. - .65 * indoor;
    if (vPosition.y < 0.) {
      vec2 p=vPosition.xz*.5;
      vec2 edge=abs(fract(p+.5)-.5)/max(fwidth(p),vec2(.002));
      tinted*=.92+.08*smoothstep(0.,1.0,min(edge.x,edge.y));
    }
    outColor=vec4(pow(max(tinted,vec3(0)),vec3(.4545)),1.);
  }`;
  const program = gl.createProgram();
  for (const [kind, source] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]) {
    const shader = gl.createShader(kind);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  for (let i=0; i<3; i++) {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i,3,gl.FLOAT,false,36,i*12);
  }
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0,0,0,0);
  const loc = Object.fromEntries(['eye','right','up','forward','fov'].map(k=>[k,gl.getUniformLocation(program,k)]));
  const indexType = indices instanceof Uint16Array ? gl.UNSIGNED_SHORT : gl.UNSIGNED_INT;
  return () => {
    const ratio = Math.min(window.devicePixelRatio || 1, (viewport.clientWidth <= 700 ? 2 : 1.6), 1300 / Math.max(viewport.clientWidth,viewport.clientHeight,1));
    const w = Math.max(1, Math.round(viewport.clientWidth * ratio));
    const h = Math.max(1, Math.round(viewport.clientHeight * ratio));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    const aspect=w/h, focal=2.24;
    const s=Math.sin(camera.turn), c=Math.cos(camera.turn), y=Math.sin(camera.tilt), r=Math.cos(camera.tilt);
    const scale = camera.radius * Math.max(1, (camera.portraitFit ?? .94)/aspect);
    const out = [s*r,y,c*r];
    const target = camera.target;
    gl.viewport(0,0,w,h);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform3f(loc.eye,target[0]+scale*out[0],target[1]+scale*out[1],target[2]+scale*out[2]);
    gl.uniform3f(loc.right,c,0,-s);
    gl.uniform3f(loc.up,-s*y,r,-c*y);
    gl.uniform3f(loc.forward,-out[0],-out[1],-out[2]);
    gl.uniform2f(loc.fov,focal/aspect,focal);
    gl.drawElements(gl.TRIANGLES,indices.length,indexType,0);
  };
}

function usePoster() {
  render = null;
  viewport.dataset.state = 'fallback';
  canvas.hidden = true;
  canvas.tabIndex = -1;
  poster.hidden = false;
  zoomBar.hidden = true;
  help.hidden = true;
  for (const button of controls) {
    button.disabled = true;
    button.setAttribute('aria-pressed', String(button.dataset.view === 'street'));
  }
  label.textContent = 'Street render';
  live.textContent = 'Interactive 3D is unavailable. The street render and GLB download still work.';
}
async function start() {
  const gl = canvas.getContext('webgl2', {alpha:true,antialias:true,depth:true});
  if (!gl) return usePoster();
  const timeout = new AbortController();
  const timer = setTimeout(() => timeout.abort(), 15000);
  let response;
  try { response = await fetch('./model/uttara-walkup.glb', {signal:timeout.signal}); }
  finally { if (!response?.ok) clearTimeout(timer); }
  if (!response?.ok) throw new Error('Model download failed');
  let bytes;
  try { bytes = await response.arrayBuffer(); }
  finally { clearTimeout(timer); }
  const mesh = parseGlb(bytes);
  render = scene(gl,mesh);
  bindInput();
  new ResizeObserver(schedule).observe(viewport);
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); usePoster(); });
  render();
  if (gl.getError() !== gl.NO_ERROR) throw new Error('3D draw failed');
  canvas.hidden = false;
  canvas.tabIndex = 0;
  poster.hidden = true;
  viewport.dataset.state = 'ready';
  zoomBar.hidden = false;
  help.hidden = false;
  for (const button of controls) button.disabled = false;
  live.textContent = 'Street view';
}
start().catch(usePoster);
