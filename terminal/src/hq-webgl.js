// Optional depth-tested hardware-capable WebGL renderer. CPU constructs
// original geometry, GPU transforms world vertices and rasterizes triangles.
// No external models, textures or dependencies. Software WebGL is also valid.
import {cameraFor,scene,NEAR} from "./hq-3d.mjs";
const FAR=2600;
const VERTEX=String.raw`attribute vec3 aPosition;
attribute vec3 aColor;
uniform vec3 uCamera;
uniform vec4 uBasis;
uniform vec2 uScale;
varying vec3 vColor;
void main(){
 vec3 p=aPosition-uCamera;
 float depth=p.y*uBasis.x+p.z*uBasis.y;
 float vertical=p.y*uBasis.z+p.z*uBasis.w;
 gl_Position=vec4(p.x*uScale.x,vertical*uScale.y,
  depth*${(FAR+NEAR)/(FAR-NEAR)}-${2*FAR*NEAR/(FAR-NEAR)},depth);
 vColor=aColor;
}`;
const FRAGMENT="precision mediump float; varying vec3 vColor; void main(){gl_FragColor=vec4(vColor,1.0);}";
function rgb(c){return [1,3,5].map(i=>parseInt(c.slice(i,i+2),16)/255)}
export function meshVertices(faces){
 const vertices=[];
 for(const f of faces){
  const p=f.vertices;if(!p||p.length<3)continue;const color=rgb(f.color);
  for(let i=1;i<p.length-1;i++)for(const v of [p[0],p[i],p[i+1]])vertices.push(...v,...color);
 }
 return new Float32Array(vertices);
}
export function createWebGL(canvas){
 const gl=canvas.getContext("webgl",{alpha:false,antialias:true,depth:true});
 if(!gl)return null;
 function shader(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){gl.deleteShader(s);throw Error("Shader compilation unavailable")}return s}
 const a=shader(gl.VERTEX_SHADER,VERTEX),b=shader(gl.FRAGMENT_SHADER,FRAGMENT),program=gl.createProgram();
 gl.attachShader(program,a);gl.attachShader(program,b);gl.linkProgram(program);gl.deleteShader(a);gl.deleteShader(b);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS)){gl.deleteProgram(program);throw Error("Renderer link unavailable")}
 const buf=gl.createBuffer(),position=gl.getAttribLocation(program,"aPosition"),color=gl.getAttribLocation(program,"aColor"),
 camera=gl.getUniformLocation(program,"uCamera"),basis=gl.getUniformLocation(program,"uBasis"),scale=gl.getUniformLocation(program,"uScale");
 let lost=false;
 canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();lost=true});
 // Fallback remains active after context loss until page reload.
 function draw(h,w,height,world,dpr){
  if(lost||gl.isContextLost())return false;
  const c=cameraFor(h,w,height),vertices=meshVertices(scene(h,c,world));
  if(!vertices.length||vertices.length>360000)return false;
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(height*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(height*dpr)}
  gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(.025,.05,.085,1);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.useProgram(program);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(position);gl.enableVertexAttribArray(color);
  gl.vertexAttribPointer(position,3,gl.FLOAT,false,24,0);gl.vertexAttribPointer(color,3,gl.FLOAT,false,24,12);
  gl.uniform3f(camera,c.x,c.y,c.z);gl.uniform4f(basis,c.fy,c.fz,c.uy,c.uz);gl.uniform2f(scale,c.f/(w/2),c.f/(height/2));
  gl.drawArrays(gl.TRIANGLES,0,vertices.length/6);
  return true;
 }
 return {draw};
}
