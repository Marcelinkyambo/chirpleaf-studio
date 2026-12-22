import * as T from 'three';
export { T };
export const C = h => new T.Color(h), V = (x, y, z) => new T.Vector3(x, y, z), S = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
// one soft "clay" shader: wrapped key light, sky fill, bounce, velvet rim, small highlight. Cheap enough for software rendering.
export const mat = (o = {}) => new T.ShaderMaterial({
  vertexColors: !!o.vc, side: o.double || o.bite ? T.DoubleSide : T.FrontSide, transparent: o.alpha !== undefined, premultipliedAlpha: true, depthWrite: o.alpha === undefined, defines: o.bite ? { BITE: 1 } : {},
  uniforms: { col: { value: C(o.col || '#ffffff') }, gloss: { value: o.gloss ?? .12 }, rim: { value: o.rim ?? .35 }, glow: { value: o.glow ?? 0 }, alpha: { value: o.alpha ?? 1 }, bite: { value: [0, 1, 2].map(() => new T.Vector4(0, 0, 0, 0)) }, inner: { value: C(o.inner || '#ffffff') } },
  vertexShader: `varying vec3 n,v,k,lp; varying float hy; void main(){ lp=position; n=normalize(normalMatrix*normal); vec4 p=modelViewMatrix*vec4(position,1.); v=-p.xyz; hy=(modelMatrix*vec4(position,1.)).y;
    #ifdef USE_COLOR
    k=color;
    #else
    k=vec3(1.);
    #endif
    gl_Position=projectionMatrix*p; }`,
  fragmentShader: `uniform vec3 col,inner; uniform vec4 bite[3]; uniform float gloss,rim,glow,alpha; varying vec3 n,v,k,lp; varying float hy; void main(){
    #ifdef BITE
    for(int i=0;i<3;i++) if(distance(lp,bite[i].xyz)<bite[i].w) discard;
    #endif
    vec3 N=normalize(n)*(gl_FrontFacing?1.:-1.),E=normalize(v),L=normalize(vec3(-.45,.8,.75));
    float d=dot(N,L), w=clamp(d*.62+.38,0.,1.); w=w*w*(3.-2.*w)*.55+w*.45; float f=pow(1.-max(dot(N,E),0.),2.6);
    vec3 a=col*k;
    #ifdef BITE
    if(!gl_FrontFacing) a=inner;
    #endif
    vec3 shade=a*a*vec3(.80,.62,.78)+a*vec3(.10,.10,.16); vec3 c=mix(shade,a*1.02,w);
    c+=a*vec3(.20,.17,.10)*max(-N.y,0.)*.6; c+=(a*.7+vec3(.10,.09,.08))*f*rim*.55*(.35+.65*clamp(N.y*.5+.6,0.,1.));
    c+=a*pow(max(dot(normalize(L+E),N),0.),5.)*.05; c*=mix(.80,1.,smoothstep(.0,.9,hy)); c=mix(c,a,glow);
    gl_FragColor=vec4(pow(clamp(c,0.,1.),vec3(1./2.2))*alpha,alpha); }` });
export const mesh = (g, m, x = 0, y = 0, z = 0) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); return o; };
export const ball = (r, m, x, y, z, sx = 1, sy = 1, sz = 1, q = 28) => { const o = mesh(new T.SphereGeometry(r, q, Math.round(q * .75)), m, x, y, z); o.scale.set(sx, sy, sz); return o; };
export const tube = (pts, r, m, q = 10) => mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts.map(p => V(...p))), 16, r, q), m);


// ---- shape helpers
export const lathe = (pts, m, q = 48) => mesh(new T.LatheGeometry(new T.SplineCurve(pts.map(p => new T.Vector2(...p))).getPoints(56).map(p => new T.Vector2(Math.max(0, p.x), p.y)), q), m);
export const paint = (o, f) => { const g = o.geometry, p = g.attributes.position, c = []; for (let i = 0; i < p.count; i++) { const k = C('#fff'); f(k, p.getX(i), p.getY(i), p.getZ(i)); c.push(k.r, k.g, k.b); } g.setAttribute('color', new T.Float32BufferAttribute(c, 3)); return o; };
export const leaf = (L, w, col, droop = .12) => { const q = new T.SphereGeometry(1, 28, 18), a = q.attributes.position, lc = []; for (let i = 0; i < a.count; i++) { const X = a.getX(i), Y = a.getY(i), Z = a.getZ(i), t = (X + 1) / 2, b = Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(t, .8))), .8), k = C(col); k.lerp(C(col).multiplyScalar(.45), S(.13, .02, Math.abs(Z * b)) * .5 * S(.95, .8, t)); lc.push(k.r, k.g, k.b); a.setXYZ(i, t * L, (Y * .045 + .16 * Math.sin(t * 2.6) - droop * t * t + .1 * Math.abs(Z) * b) * L, Z * b * w * L); } q.setAttribute('color', new T.Float32BufferAttribute(lc, 3)); q.computeVertexNormals(); return mesh(q, mat({ vc: 1, gloss: .2, rim: .3, double: 1 })); };
export const ext = (shape, d, m, bev = .06, q = 14) => { const g = new T.ExtrudeGeometry(shape, { depth: d, bevelEnabled: bev > 0, bevelThickness: bev, bevelSize: bev, bevelSegments: 5, curveSegments: q }); g.translate(0, 0, -d / 2); return mesh(g, m); };
export const shape = pts => { const s = new T.Shape(); const c = new T.SplineCurve([...pts, pts[0]].map(p => new T.Vector2(...p))).getPoints(pts.length * 9); s.setFromPoints(c.slice(0, -1)); return s; };
export const poly = pts => { const s = new T.Shape(); s.setFromPoints(pts.map(p => new T.Vector2(...p))); return s; };
export const G = (...k) => { const g = new T.Group(); k.flat().forEach(o => o && g.add(o)); return g; };
export const put = (o, x, y, z, rx = 0, ry = 0, rz = 0, s) => { o.position.set(x, y, z); o.rotation.set(rx, ry, rz); if (s) o.scale.setScalar(s); return o; };
export const INK = () => mat({ col: '#2a1c18', gloss: .75, rim: .1 }), WHITE = () => mat({ col: '#ffffff', glow: 1 });
// a friendly face: returns update({t, seed, mouth, mode, look})
export const face = (par, x, y, z, s = 1, o = {}) => {
  const g = new T.Group(); g.position.set(x, y, z); g.scale.setScalar(s); g.rotation.set(o.rx || 0, o.ry || 0, 0); par.add(g); const gap = o.gap ?? .3, ink = INK(), E = [];
  for (const d of [-1, 1]) { const e = new T.Group(); e.position.set(d * gap, 0, o.curve ? -o.curve * gap * gap : 0); g.add(e); const op = G(ball(.125, ink, 0, 0, 0, 1, 1.18, .5, 20), ball(.045, WHITE(), -.035, .055, .062, 1, 1, .4, 10), ball(.02, WHITE(), .04, -.05, .062, 1, 1, .4, 8)); const hp = mesh(new T.TorusGeometry(.105, .028, 8, 18, Math.PI), ink, 0, -.04, .04), cl = mesh(new T.TorusGeometry(.105, .026, 8, 18, Math.PI), ink, 0, .03, .04); cl.rotation.z = Math.PI; e.add(op, hp, cl); E.push({ op, hp, cl }); if (!o.nocheek) g.add(ball(.1, mat({ col: o.cheek || '#ff7a7a', rim: .1, gloss: 0 }), d * (gap + .17), -.19, -.035 - (o.curve || 0) * (gap + .17) ** 2, 1.15, .72, .35, 16)); }
  const sm = mesh(new T.TorusGeometry(.12, .026, 8, 18, Math.PI * .8), ink, 0, -.12, .05); sm.rotation.z = Math.PI * 1.1; const mo = G(ball(.13, mat({ col: '#8a1f2c', rim: 0, gloss: 0 }), 0, -.22, .02, 1, 1, .35, 18), ball(.08, mat({ col: '#ff8590', rim: 0 }), 0, -.27, .045, 1, .7, .35, 14)); g.add(sm, mo);
  return q => { const bl = ((q.t * .31 + (o.seed || 0) * .37) % 1) < .045; E.forEach(e => { e.hp.visible = q.mode === 'happy'; e.cl.visible = q.mode === 'closed' || (q.mode !== 'happy' && bl); e.op.visible = !e.hp.visible && !e.cl.visible; }); const m = q.mouth || 0; mo.visible = m > .06; sm.visible = !mo.visible; mo.scale.set(1, .3 + .8 * m, 1); mo.position.y = .06 * m; };
};
export const cl = x => Math.min(1, Math.max(0, x)), sm = x => S(0, 1, x), pop = x => x <= 0 ? 0 : x >= 1 ? 1 : 1 + Math.pow(2, -9 * x) * Math.sin((x * 9 - .75) * 2 * Math.PI / 3), lerp = (a, b, k) => a + (b - a) * k, hop = x => { x = cl(x); return 4 * x * (1 - x); }, sin = Math.sin, cos = Math.cos, pi = Math.PI, abs = Math.abs;
