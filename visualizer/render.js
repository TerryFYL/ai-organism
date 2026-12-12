// Orthographic camera shared by the GPU, software renderer and HTML annotations.
const mesh = decodeHumanAnatomy();
const model = document.getElementById('model');
const surface = document.createElement('canvas');
model.append(surface);
let gpu, width, height, unit, yaw = 0;

function project(x,y,z) {
  return [width/2 + unit*(x*Math.cos(yaw)+z*Math.sin(yaw)), height/2 - unit*(y-9.165)];
}

function diagram() {
  const canvas = document.getElementById('diagram');
  canvas.width = width*2;
  canvas.height = height*2;
  const c = canvas.getContext('2d');
  c.translate(width,height);
  c.scale(2,2);
  const r = unit*10.85, a = unit*9.1;
  function line(x,y,u,v) {
    c.beginPath(); c.moveTo(x,y); c.lineTo(u,v); c.stroke();
  }
  c.lineWidth = .8;
  c.strokeStyle = '#829ec417';
  for(let i=-12;i<=12;i++){
    line(i*unit,-r, i*unit,r);
    line(-r,i*unit,r,i*unit);
  }
  c.strokeStyle = '#e3b26b99';
  c.strokeRect(-a,-a,2*a,2*a);
  for(const size of [r,r+4,r*.618]){
    c.beginPath(); c.arc(0,0,size,0,Math.PI*2); c.stroke();
    c.strokeStyle = '#e3b26b35';
  }
  for(let i=0;i<180;i++){
    c.strokeStyle = i%5 ? '#e3b26b55' : '#edc184bb';
    line(0,r+6,0,r+(i%5?9:14));
    c.rotate(Math.PI/90);
  }
  c.strokeStyle = '#e3b26b44';
  c.setLineDash([3,6]);
  line(0,-r,0,r); line(-r,0,r,0);
  line(-a,-a,a,a); line(-a,a,a,-a);
}

// Offline rasterization with interpolated lighting and a per-pixel depth test.
function software(){
  const {positions:p,normals:n,indices:t} = mesh.body;
  const scale = Math.min(2,window.devicePixelRatio || 1.5);
  const w = surface.width = Math.round(width*scale);
  const h = surface.height = Math.round(height*scale);
  const ctx = surface.getContext('2d');
  const img = ctx.createImageData(w,h), pixels = img.data;
  const depth = new Float32Array(w*h).fill(-Infinity);
  const co = Math.cos(yaw), si = Math.sin(yaw);
  const points = [];
  for(let i=0;i<p.length;i+=3){
    const [x,y] = project(p[i],p[i+1],p[i+2]);
    const nx = n[i]*co+n[i+2]*si, nz = n[i+2]*co-n[i]*si;
    const light = .33+.68*Math.max(0,-.5*nx+.55*n[i+1]+.65*nz)+.6*(1-Math.abs(nz))**3;
    points.push([x*scale,y*scale,p[i+2]*co-p[i]*si,light]);
  }
  for(let i=0;i<t.length;i+=3){
    const [x,y,z,l] = points[t[i]], [u,v,q,m] = points[t[i+1]], [a,b,r,s] = points[t[i+2]];
    const area = (v-b)*(x-a)+(a-u)*(y-b);
    if(!area) continue;
    const right = Math.min(w-1,Math.max(x,u,a)), bottom = Math.min(h-1,Math.max(y,v,b));
    for(let j=Math.max(0,Math.ceil(Math.min(y,v,b)));j<=bottom;j++){
      for(let k=Math.max(0,Math.ceil(Math.min(x,u,a)));k<=right;k++){
        const f = ((v-b)*(k-a)+(a-u)*(j-b))/area;
        const g = ((b-y)*(k-a)+(x-a)*(j-b))/area;
        if(f<0 || g<0 || f+g>1) continue;
        const d = f*z+g*q+(1-f-g)*r, idx = j*w+k;
        if(depth[idx]>=d) continue;
        depth[idx] = d;
        const value = f*l+g*m+(1-f-g)*s;
        pixels[4*idx] = 255*value;
        pixels[4*idx+1] = 196*value;
        pixels[4*idx+2] = 144*value;
        pixels[4*idx+3] = 255;
      }
    }
  }
  ctx.putImageData(img,0,0);
  document.getElementById('renderer').textContent = 'CANVAS 3D  /  13,524 VERTICES';
}

function renderBody(){
  const canvas = document.getElementById('contours');
  canvas.width = width*2;
  canvas.height = height*2;
  const c = canvas.getContext('2d'), s = mesh.slices;
  c.scale(2,2);
  c.strokeStyle = '#ffe2b72e';
  c.lineWidth = .6;
  c.beginPath();
  for(let i=0; i<s.length; i+=6){
    c.moveTo(...project(s[i],s[i+1],s[i+2]));
    c.lineTo(...project(s[i+3],s[i+4],s[i+5]));
  }
  c.stroke();
  if(gpu) gpu();
  else software();
}

async function accelerate(){
  if(location.protocol === 'file:' || !navigator.onLine) return;
  try {
    const T = await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js');
    const renderer = new T.WebGLRenderer({alpha:true,antialias:true});
    renderer.setPixelRatio(Math.min(2,devicePixelRatio));
    const scene = new T.Scene(), camera = new T.OrthographicCamera();
    camera.position.z = 40;
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position',new T.BufferAttribute(mesh.body.positions,3));
    geometry.setAttribute('normal',new T.BufferAttribute(mesh.body.normals,3));
    geometry.setIndex(new T.BufferAttribute(mesh.body.indices,1));
    const body = new T.Mesh(geometry,new T.MeshPhongMaterial({color:0xffcea3,shininess:24}));
    body.position.y = -9.165;
    const key = new T.DirectionalLight(0xffebd5,2.15);
    key.position.set(-4,6,6);
    const rim = new T.DirectionalLight(0x91dfff,2.6);
    rim.position.set(4,1,-3);
    scene.add(body,key,rim,new T.AmbientLight(0xffefdf,.62));
    gpu = () => {
      const x = width/(2*unit), y = height/(2*unit);
      Object.assign(camera,{left:-x,right:x,top:y,bottom:-y});
      camera.updateProjectionMatrix();
      body.rotation.y = yaw;
      renderer.setSize(width,height,false);
      renderer.render(scene,camera);
    };
    gpu();
    model.replaceChildren(renderer.domElement);
    document.getElementById('renderer').textContent = 'WEBGL  /  13,524 VERTICES';
    renderer.domElement.addEventListener('webglcontextlost',fallback);
  } catch { fallback(); }
}
function fallback(){
  gpu = null;
  model.replaceChildren(surface);
  software();
}
