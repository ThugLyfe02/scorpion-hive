// Deterministic local survival game. No server-side rewards or provider access.
export const STEP=1/60,W=800,H=520,MAX_WAVES=6;
export const UPGRADES=Object.freeze({rapid:"Rapid pulse",reach:"Extended field",armor:"Repair + armor"});
export const DIRECTOR_MODES=Object.freeze(["standard","adaptive"]);
export function createSwarm(mode="standard"){if(!DIRECTOR_MODES.includes(mode))throw Error("Unknown director mode");return {mode,tier:1,history:[],waveStartHp:5,waveStartTick:0,x:W/2,y:H/2,hp:5,maxHp:5,wave:1,ticks:0,waveTick:0,spawned:0,id:0,enemies:[],shots:[],effects:[],kills:0,charge:0,interval:38,range:135,invulnerable:0,status:"playing",upgrades:[]}}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
function effect(g,x,y,kind){if(g.effects.length<80)g.effects.push({x,y,kind,life:24})}
function spawn(g){
 const n=g.id++,a=(n*2.399963+g.wave*.61)%(Math.PI*2),type=g.wave===MAX_WAVES&&g.spawned===0?"boss":n%4===3&&g.wave>=2?"hunter":"drone";
 const r=type==="boss"?27:12,hp=type==="boss"?14:type==="hunter"?2:1;
 g.enemies.push({id:n,x:clamp(W/2+Math.cos(a)*450,r,W-r),y:clamp(H/2+Math.sin(a)*320,r,H-r),hp,maxHp:hp,type,r,clock:0});g.spawned++;
}
export function upgrade(g,key){
 if(g.status!=="upgrade"||!Object.hasOwn(UPGRADES,key))throw Error("Upgrade unavailable");
 if(key==="rapid")g.interval=Math.max(18,g.interval-6);
 if(key==="reach")g.range=Math.min(220,g.range+30);
 if(key==="armor"){g.maxHp=Math.min(8,g.maxHp+1);g.hp=Math.min(g.maxHp,g.hp+3)}
 g.upgrades.push(key);g.wave++;g.waveTick=0;g.spawned=0;g.shots=[];g.hp=Math.min(g.maxHp,g.hp+1);g.waveStartHp=g.hp;g.waveStartTick=g.ticks;g.status="playing";return g;
}
function hurt(g){if(g.invulnerable||g.status!=="playing")return;g.hp--;g.invulnerable=100;effect(g,g.x,g.y,"damage");if(!g.hp)g.status="lost"}
export function swarmStep(g,input={}){
 if(g.status!=="playing")return g;
 g.ticks++;g.waveTick++;g.charge=Math.max(0,g.charge-1);g.invulnerable=Math.max(0,g.invulnerable-1);g.effects=g.effects.filter(f=>--f.life>0);
 let dx=Number(Boolean(input.right))-Number(Boolean(input.left)),dy=Number(Boolean(input.down))-Number(Boolean(input.up)),mag=Math.hypot(dx,dy);
 if(mag){dx/=mag;dy/=mag}g.x=clamp(g.x+dx*210*STEP,14,W-14);g.y=clamp(g.y+dy*210*STEP,14,H-14);
 const tier=g.mode==="adaptive"?g.tier:1,count=4+g.wave*2+(tier-1)*2;if(g.spawned<count&&g.waveTick%Math.max(32,75-g.wave*5-(tier-1)*8)===1)spawn(g);
 if(input.attack&&!g.charge){
  g.charge=g.interval;effect(g,g.x,g.y,"pulse");
  for(const e of g.enemies)if(distance(e,g)<g.range+e.r){e.hp--;if(!e.hp){g.kills++;effect(g,e.x,e.y,"kill")}}
 }
 g.enemies=g.enemies.filter(e=>e.hp>0);
 for(const e of g.enemies){
  const dx=g.x-e.x,dy=g.y-e.y,d=Math.hypot(dx,dy),v=(e.type==="boss"?45:e.type==="hunter"?88:60)+g.wave*4+(tier-1)*8;
  if(d>e.r+10){e.x+=dx/d*v*STEP;e.y+=dy/d*v*STEP}
  if(distance(e,g)<e.r+12)hurt(g);
  if(e.type==="boss"&&++e.clock%(e.hp<7?100:150)===0){for(let i=0;i<8&&g.shots.length<64;i++){const a=i*Math.PI/4;g.shots.push({x:e.x,y:e.y,dx:Math.cos(a)*155,dy:Math.sin(a)*155,life:240})}}
 }
 const shots=[];for(const b of g.shots){b.x+=b.dx*STEP;b.y+=b.dy*STEP;b.life--;if(distance(b,g)<17){hurt(g);continue}if(b.life>0&&b.x>=0&&b.x<=W&&b.y>=0&&b.y<=H)shots.push(b)}g.shots=shots;
 if(g.status==="playing"&&g.spawned===count&&!g.enemies.length){g.status=g.wave===MAX_WAVES?"won":"upgrade";g.shots=[];
  if(g.mode==="adaptive"){
   const damage=Math.max(0,g.waveStartHp-g.hp),elapsed=g.ticks-g.waveStartTick;
   const next=damage>=2?Math.max(0,g.tier-1):damage===0&&elapsed<2400?Math.min(2,g.tier+1):g.tier;
   g.history.push({wave:g.wave,from:g.tier,to:next,damage,elapsed});g.tier=next;
  }
 }return g;
}
