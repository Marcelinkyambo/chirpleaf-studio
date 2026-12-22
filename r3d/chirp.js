import { T, C, V, S, mesh } from './kit.js'; import BJ from './bird/bird.json';
// Chirpleaf, version 2. Base model "Mango Bird" by Miaru3d (CC BY 4.0, sketchfab.com/miaru3d), smoothed, recoloured, re-faced and given a downy coat.
const dec = (s, A) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new A(u.buffer); };
const U = { bw: { value: new T.Matrix4() }, bi: { value: new T.Matrix4() }, bend: { value: new T.Vector3() }, on: { value: 1 } };
const VS = `attribute float ao,fl; uniform mat4 bw,bi; uniform vec3 bend; uniform float sh,len,soft; varying vec3 n,v,k,lp; varying float A,F,hy;
  void main(){ lp=position; k=color; A=ao; F=fl; vec3 q=position+normal*len*sh*fl; vec3 N=mat3(modelMatrix)*normal; vec4 w=modelMatrix*vec4(q,1.);
  if(soft>.5){ w=bi*w; N=mat3(bi)*N; float h=clamp(w.y/2.4,0.,1.3), tw=bend.z*h; mat2 R=mat2(cos(tw),-sin(tw),sin(tw),cos(tw)); w.xz=R*w.xz; N.xz=R*N.xz;
    float a=bend.x*h, H=2.4; if(abs(bend.x)>1e-3){ float cx=H/bend.x*(1.-cos(a)), cy=H/bend.x*sin(a); w.xy=vec2(cx+w.x*cos(a), (w.y>H*1.3?w.y-H*1.3:0.)+cy-w.x*sin(a)); N.xy=vec2(N.x*cos(a)+N.y*sin(a),N.y*cos(a)-N.x*sin(a)); }
    a=bend.y*h; if(abs(bend.y)>1e-3){ float cx=H/bend.y*(1.-cos(a)), cy=H/bend.y*sin(a); w.zy=vec2(cx+w.z*cos(a), (w.y>H*1.3?w.y-H*1.3:0.)+cy-w.z*sin(a)); N.zy=vec2(N.z*cos(a)+N.y*sin(a),N.y*cos(a)-N.z*sin(a)); }
    w=bw*w; N=mat3(bw)*N; }
  w.y-=len*sh*sh*fl*.35; hy=w.y; n=normalize(mat3(viewMatrix)*N); vec4 p=viewMatrix*w; v=-p.xyz; gl_Position=projectionMatrix*p; }`;
const FS = `uniform vec3 col; uniform float gloss,glow,sh,fz,fur; varying vec3 n,v,k,lp; varying float A,F,hy;
  float h1(vec3 p){ p=fract(p*.3183099+vec3(.1,.17,.13)); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
  void main(){ vec3 N=normalize(n)*(gl_FrontFacing?1.:-1.),E=normalize(v),L=normalize(vec3(-.42,.70,.72)); float al=1.,root=1.;
  if(sh>0.){ vec3 q=lp*fz,c=floor(q); float r=h1(c), len=.35+.65*r; vec3 f=fract(q)-.5-(vec3(h1(c+3.1),h1(c+5.7),h1(c+9.2))-.5)*.5; float t=sh/len; al=(1.-smoothstep(.30,.52,length(f)+t*.24))*step(t,1.)*step(.06,F)*(1.-.45*sh); if(al<.02) discard; root=mix(.86,1.12,sh)*(.93+.14*r); }
  else if(fur>.5) root=mix(1.,.90,smoothstep(.0,.3,F));
  vec3 a=col*k*root; float d=dot(N,L), wr=mix(.30,.46,fur), w=clamp((d+wr)/(1.+wr),0.,1.); w*=w*.35+.65; float ao=mix(1.,A,.85); float up=N.y*.5+.5, f=pow(1.-max(dot(N,E),0.),3.);
  vec3 warm=a*a*vec3(.34,.16,.12);                                    // light that bleeds through soft feathers
  vec3 c=a*vec3(1.04,.98,.90)*w*.98*mix(.8,1.,ao)+a*mix(vec3(.46,.38,.33),vec3(.46,.50,.56),up)*ao*.98+warm*(1.-w)*ao;
  c+=(a*.55+.05)*f*mix(.18,.42,fur)*(.3+.7*up)*ao; c+=vec3(1.)*gloss*pow(max(dot(normalize(L+E),N),0.),38.)*.8; c*=mix(.84,1.,smoothstep(.0,.8,hy)); c=mix(c,a,glow);
  c=c/(1.+max(c-.82,0.)*.55); gl_FragColor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2))*al,al); }`;
const M = (o = {}) => new T.ShaderMaterial({ vertexColors: true, vertexShader: VS, fragmentShader: FS, side: o.double ? T.DoubleSide : T.FrontSide, transparent: !!o.sh, depthWrite: !o.sh, blending: o.sh ? T.CustomBlending : T.NoBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor, premultipliedAlpha: true,
  uniforms: { bw: U.bw, bi: U.bi, bend: U.bend, col: { value: C(o.col || '#fff') }, gloss: { value: o.gloss ?? 0 }, glow: { value: o.glow ?? 0 }, sh: { value: o.sh || 0 }, len: { value: o.len || 0 }, fz: { value: o.fz || 60 }, fur: { value: o.fur ? 1 : 0 }, soft: { value: o.rigid ? 0 : 1 } } });
const fillA = (g, ao = 1, fl = 0) => { const n = g.attributes.position.count; if (!g.attributes.color) g.setAttribute('color', new T.Float32BufferAttribute(new Float32Array(n * 3).fill(1), 3)); if (!g.attributes.ao) g.setAttribute('ao', new T.Float32BufferAttribute(new Float32Array(n).fill(ao), 1)); if (!g.attributes.fl) g.setAttribute('fl', new T.Float32BufferAttribute(new Float32Array(n).fill(fl), 1)); return g; };
const geo = (n, ox = 0, oy = 0, oz = 0) => { const j = BJ[n], p = dec(j.p, Float32Array), g = new T.BufferGeometry(); for (let i = 0; i < p.length; i += 3) { p[i] -= ox; p[i + 1] -= oy; p[i + 2] -= oz; } g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(dec(j.n, Float32Array), 3)); g.setIndex(new T.BufferAttribute(dec(j.i, Uint32Array), 1)); g.userData.tex = dec(j.c, Uint8Array); g.setAttribute('ao', new T.Float32BufferAttribute(Float32Array.from(dec(j.a, Uint8Array), x => x / 255), 1)); return g; };
const paint = (g, f) => { const p = g.attributes.position, c = [], fl = [], k = C('#fff'); for (let i = 0; i < p.count; i++) { k.set('#fff'); fl.push(f(k, p.getX(i), p.getY(i), p.getZ(i), i) ?? 0); c.push(k.r, k.g, k.b); } g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); g.setAttribute('fl', new T.Float32BufferAttribute(fl, 1)); return g; };
const ball = (r, m, x, y, z, sx = 1, sy = 1, sz = 1, q = 30) => { const o = mesh(fillA(new T.SphereGeometry(r, q, Math.round(q * .75))), m, x, y, z); o.scale.set(sx, sy, sz); return o; };
const furry = (g, len, fz, layers, order) => { const G = new T.Group(); G.add(mesh(g, M({ fur: 1 }))); for (let i = 1; i <= layers; i++) { const m = mesh(g, M({ fur: 1, sh: i / layers, len, fz })); m.renderOrder = order + i; m.frustumCulled = false; G.add(m); } return G; };
export function build() {
  const top = new T.Group(), root = new T.Group(), body = new T.Group(), PY = .35; top.add(root); top.scale.setScalar(1.1); root.add(body); body.position.y = PY; const at = (o, x, y, z) => { o.position.set(x, y - PY, z); body.add(o); return o; };
  const EX = .345, EY = 1.80, BYY = 1.49, BZ = .70;
  const bg = paint(geo('body', 0, PY, 0), (k, x, y, z) => { y += PY; const fr = S(-.05, .5, z);
    k.copy(C('#ffd03f')); k.lerp(C('#ffe06a'), fr * S(1.5, .7, y)); const top = S(1.75, 2.5, y + .34 * S(.3, -.8, z) - .10 * fr); k.lerp(C('#ff9a4d'), S(1.5, 2.2, y + .5 * S(.3, -.8, z)) * .8); k.lerp(C('#fb7a5c'), top);
    k.lerp(C('#fffbe6'), fr * S(1.0, .55, Math.hypot(x / .66, (y - .86) / .62)) * .92);
    for (const d of [-1, 1]) k.lerp(C('#ff7d6e'), .72 * S(1, .2, Math.hypot(x - d * .60, (y - 1.47) * 1.25) / .20) * S(.1, .4, z));
    const de = Math.min(Math.hypot(x - EX, y - EY), Math.hypot(x + EX, y - EY)), db = Math.hypot(x, (y - BYY) * .9); const face = z > .2 ? Math.min(S(.20, .36, de), S(.20, .36, db)) : 1; return face * S(.34, .55, y); });
  body.add(furry(bg, .085, 46, 9, 10));
  // where the body surface is, for seating the face
  const ray = new T.Raycaster(), bm = mesh(bg, new T.MeshBasicMaterial()); bm.updateMatrixWorld(true); const surf = (x, y) => { ray.set(V(x, y - PY, 4), V(0, 0, -1)); const h = ray.intersectObject(bm)[0]; return h ? h.point.z : .8; };
  // eyes: big, dark and warm, with a soft lower glow and two catch-lights
  const eyes = [], white = M({ col: '#ffffff', glow: 1 }), lidM = M({ col: '#ffb04a' }), ink = M({ col: '#3b2117' });
  for (const d of [-1, 1]) {
    const e = at(new T.Group(), d * EX, EY, surf(d * EX, EY) - .055), fw = .75 - e.position.z; e.rotation.set(-.10, d * .36, 0); const open = new T.Group(); open.position.z = fw; e.add(open);
    const g = new T.SphereGeometry(.205, 40, 30); fillA(g); paint(g, (k, x, y, z) => { k.copy(C('#1c0f0c')); k.lerp(C('#7a4424'), S(.05, -.17, y) * S(.215, .12, Math.hypot(x, y)) * .85); return 0; }); const b = mesh(g, M({ gloss: .5 })); b.scale.set(1, 1.14, .62); open.add(b);
    const hi = new T.Group(); open.add(hi); hi.add(ball(.066, white, -.058, .090, .102, 1, 1.05, .35, 16), ball(.027, white, .062, -.075, .112, 1, 1, .35, 12));
    const lid = mesh(fillA(new T.SphereGeometry(.224, 30, 16, 0, Math.PI * 2, 0, Math.PI / 2)), lidM); lid.scale.set(1.02, 1.15, .68); lid.position.z = fw; e.add(lid);
    const arc = (r, t, y, rz) => { const m = mesh(fillA(new T.TorusGeometry(r, t, 12, 28, Math.PI)), ink, 0, y, .095); m.rotation.z = rz; m.scale.set(1, .85, .8); e.add(m); return m; }; const happy = arc(.15, .036, -.05, 0), shut = arc(.15, .034, .03, Math.PI);
    const cover = ball(.20, M({ col: '#ffb848' }), 0, 0, fw - .012, 1.04, 1.12, .52); e.add(cover); happy.position.z = shut.position.z = fw + .085; const brow = mesh(fillA(new T.CapsuleGeometry(.026, .12, 6, 12)), M({ col: '#d8603f' }), d * .02, .33, surf(d * EX, EY + .34) - e.position.z + .055); brow.rotation.z = Math.PI / 2 - d * .2; e.add(brow); eyes.push({ open, hi, lid, happy, shut, brow, cover });
  }
  // beak: the model's own two halves, opened from the jaw
  const bk = at(new T.Group(), 0, BYY, BZ); bk.scale.set(1.24, 1.0, 1.0); const beakP = d => (k, x, y, z) => { k.copy(C(d ? '#f58a1f' : '#ff9d2b')); k.lerp(C('#e8701a'), S(.18, .36, z) * .45); return 0; };
  const up = mesh(paint(geo('beakT', 0, 1.37, .70), beakP(0)), M({ gloss: .10 })), lo = new T.Group(); lo.add(mesh(paint(geo('beakB', 0, 1.33, .70), beakP(1)), M({ gloss: .08 }))); up.position.y = -.075; lo.position.y = -.09; bk.add(up, lo); up.geometry.attributes.ao.array.fill(1); lo.children[0].geometry.attributes.ao.array.fill(.95);
  const mouth = ball(.125, M({ col: '#7d1a28' }), 0, -.07, .035, 1, 1, .75, 22), tongue = ball(.075, M({ col: '#ff8a90' }), 0, -.012, .15, 1, .42, 1.35, 18); bk.add(mouth); lo.add(tongue);
  // wings
  const wings = []; for (const d of [-1, 1]) { const w = at(new T.Group(), d * .80, 1.50, .02), r = new T.Group(), tw = new T.Group(); w.add(r); r.add(tw); const g = paint(geo(d > 0 ? 'wingL' : 'wingR', d * .876, 1.50, .03), (k, x, y, z) => { k.copy(C('#ffb93a')); k.lerp(C('#ff9348'), S(-.25, -.62, y)); k.lerp(C('#f8745a'), S(-.58, -.86, y) * .85); return S(.02, -.2, y) * .8 + .2; }); const f = furry(g, .06, 50, 5, 30); tw.add(f); tw.scale.set(1.25, 1.42, .95); wings.push({ w, r, tw, d }); }
  const jam = new T.Group(), jm = M({ col: '#d3162f', gloss: .5 }); jam.add(ball(.13, jm, 0, -.86, .05), ball(.08, jm, .05, -.72, .12), ball(.06, jm, -.02, -.95, .1)); wings[1].tw.add(jam);
  // legs and toes
  const legs = []; for (const d of [-1, 1]) { const l = new T.Group(); l.position.set(d * .36, .42, .02); root.add(l); const g = paint(geo(d > 0 ? 'legL' : 'legR', d * .342, .42, 0), (k, x, y, z) => { k.copy(C('#ff9d2b')); k.lerp(C('#e8741d'), S(-.18, -.42, y) * .55); return 0; }); const m = mesh(g, M({ rigid: 1 })); m.scale.set(1.12, 1, 1.12); l.add(m); legs.push({ l }); }
  // sprout: the model's own leaves
  const sp = at(new T.Group(), 0, 2.60, 0), leaves = []; for (const [n, d] of [['leafA', 1], ['leafB', -1]]) { const m = new T.Group(); const g = geo(n, 0, 2.60, 0), t = g.userData.tex; paint(g, (k, x, y, z, i) => { k.setRGB(t[i * 3] / 255, t[i * 3 + 1] / 255, t[i * 3 + 2] / 255, T.SRGBColorSpace); const L = k.r * .3 + k.g * .6 + k.b * .1; k.copy(C('#3f9a2a')).lerp(C('#86dc4e'), S(.12, .62, L)); return 0; }); const q = mesh(g, M({ double: 1, gloss: .06 })); m.add(q); m.rotation.x = d > 0 ? .62 : .35; m.rotation.y = d > 0 ? .25 : 0; sp.add(m); leaves.push({ m, d }); } sp.scale.setScalar(1.08);
  // crown
  const crown = new T.Group(), gm = M({ col: '#ffc62e', gloss: .5, double: 1 }), cg = new T.CylinderGeometry(.50, .42, .32, 60, 6, true), ca = cg.attributes.position; for (let i = 0; i < ca.count; i++) { const y = ca.getY(i), a = Math.atan2(ca.getZ(i), ca.getX(i)); if (y > 0) ca.setY(i, y * (1 + 1.5 * Math.pow(Math.abs(Math.cos(a * 3)), 1.2))); } cg.computeVertexNormals(); crown.add(mesh(fillA(cg), gm)); crown.add(mesh(fillA(new T.TorusGeometry(.425, .05, 12, 60).rotateX(Math.PI / 2)), gm, 0, -.15, 0)); for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; crown.add(ball(.065, M({ col: ['#ff4f5e', '#45b8f0'][i % 2], gloss: .4 }), Math.cos(a) * .505, .41, Math.sin(a) * .505, 1, 1, 1, 14)); } at(crown, 0, 2.66, 0);
  const pose = q => {
    const s = q.sq || 0, ln = q.lean || 0, nd = q.nod || 0, a0 = q.step || 0; root.position.y = (q.lift || 0) / 100; root.rotation.y = q.yaw || 0; body.position.y = PY; body.scale.set(1 + s * .55, 1 - s, 1 + s * .55); body.rotation.set(nd * .35, 0, -ln * .45); U.bend.value.set(ln * .95, nd * .9, (q.tw || 0) + (q.yaw || 0) * .18);
    const m = q.mouth || 0; lo.rotation.x = m * .62; up.rotation.x = -m * .26; mouth.visible = m > .03; mouth.scale.set(1, .35 + .75 * m, .75); tongue.visible = m > .22;
    eyes.forEach(e => { const hp = q.eyes === 'happy', cl = q.eyes === 'closed' ? 1 : (q.blink || 0), sh = !hp && cl > .85; e.open.visible = !hp && !sh; e.happy.visible = hp; e.shut.visible = sh; e.cover.visible = hp || sh; e.lid.visible = !hp && !sh && cl > .02; e.lid.rotation.x = -1.5 + 1.95 * cl; e.hi.position.set((q.lx || 0) * .045, (q.ly || 0) * .045, 0); e.brow.position.y = .335 + .06 * (q.brow || 0); });
    [q.wl, q.wr].forEach((a, i) => { const w = wings[i], d = w.d, A = Math.max(.10, a || 0); w.r.rotation.set(-(q.wf || 0), 0, d * A); w.tw.rotation.y = -d * (1.22 * S(.25, 1.35, A) + (q.wt || 0)); w.w.position.y = 1.50 - PY + .06 * S(1, 2.6, A); });
    legs.forEach((l, i) => { const a = a0 + i * Math.PI, f = Math.max(0, Math.sin(a)); l.l.position.y = .42 + f * .2 * (q.leg || 1); l.l.rotation.x = -.5 * Math.cos(a) * (q.stride || 0) + ((q.lift || 0) > 12 ? .45 : 0); });
    sp.rotation.set((q.spx || 0) + nd * .5, 0, (q.spr || 0)); leaves.forEach(l => { l.m.rotation.z = l.d * (.42 + (q.flap || 0) * .8); }); crown.visible = q.hat === 'crown'; if (crown.visible) crown.position.y = 2.66 - PY + (q.hatY || 0); jam.visible = !!q.jam;
    top.updateMatrixWorld(true); U.bw.value.copy(body.matrixWorld); U.bi.value.copy(body.matrixWorld).invert();
  };
  return { root: top, pose };
}
