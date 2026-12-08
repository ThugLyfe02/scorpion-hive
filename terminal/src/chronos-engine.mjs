// CHRONOS: deterministic time-loop puzzles, recorded movement echoes.
export const STEP=1/60, W=720,H=460, R=12, LIMIT=1800, MAX_ECHOES=3;
export const LEVELS=Object.freeze([
 {name:"THE FIRST ECHO",spawn:[80,230],plates:[[180,110]],walls:[{x:350,y:0,w:26,h:180},{x:350,y:280,w:26,h:180}],door:{x:350,y:180,w:26,h:100},exit:[650,230]},
 {name:"THE TWIN PARADOX",spawn:[80,230],plates:[[180,100],[180,360]],walls:[{x:350,y:0,w:26,h:180},{x:350,y:280,w:26,h:180}],door:{x:350,y:180,w:26,h:100},exit:[650,230]},
 {name:"THE LAST TIMELINE",spawn:[70,230],plates:[[130,80],[130,380],[270,230]],walls:[{x:400,y:0,w:26,h:170},{x:400,y:290,w:26,h:170},{x:210,y:105,w:20,h:65},{x:210,y:290,w:20,h:65}],door:{x:400,y:170,w:26,h:120},exit:[650,230]}
]);
export function createChronos(index=0){
 const map=LEVELS[index];if(!map)throw Error("Unknown timeline");
 return {index,map,x:map.spawn[0],y:map.spawn[1],tick:0,totalTicks:0,echoes:[],path:[map.spawn.slice()],status:"playing",rewinds:0};
}
const near=(x,y,p,r)=>Math.hypot(x-p[0],y-p[1])<=r;
export function echoPositions(g){return g.echoes.map(e=>e[Math.min(g.tick,e.length-1)])}
export function plates(g){const people=[[g.x,g.y],...echoPositions(g)];return g.map.plates.map(p=>people.some(q=>near(q[0],q[1],p,25)))}
export function doorOpen(g){return plates(g).every(Boolean)}
function collision(g,x,y,open){
 if(x<R||x>W-R||y<R||y>H-R)return true;
 const boxes=open?g.map.walls:[...g.map.walls,g.map.door];
 return boxes.some(b=>{const a=Math.max(b.x,Math.min(x,b.x+b.w)),c=Math.max(b.y,Math.min(y,b.y+b.h));return (x-a)**2+(y-c)**2<R*R});
}
export function rewind(g){
 if(g.status!=="playing"||g.tick<1||g.echoes.length>=MAX_ECHOES)throw Error("Rewind unavailable.");
 // Echoes reproduce positions, then hold their final position. They do not
 // collide with players or mutate the timeline. No path is accepted externally.
 g.echoes.push(g.path.map(p=>p.slice()));g.rewinds++;
 [g.x,g.y]=g.map.spawn;g.tick=0;g.path=[g.map.spawn.slice()];return g;
}
export function chronosStep(g,input={}){
 if(g.status!=="playing")return g;
 if(g.tick>=LIMIT){g.status="exhausted";return g}
 const dx=Number(Boolean(input.right))-Number(Boolean(input.left)),dy=Number(Boolean(input.down))-Number(Boolean(input.up)),m=Math.hypot(dx,dy)||1;
 const open=doorOpen(g),speed=180*STEP;
 if(!collision(g,g.x+dx/m*speed,g.y,open))g.x+=dx/m*speed;
 if(!collision(g,g.x,g.y+dy/m*speed,open))g.y+=dy/m*speed;
 g.tick++;g.totalTicks++;g.path.push([g.x,g.y]);
 if(near(g.x,g.y,g.map.exit,25)&&doorOpen(g))g.status="won";
 return g;
}
export function nextChronos(g){if(g.status!=="won"||g.index+1>=LEVELS.length)throw Error("Next timeline unavailable");return createChronos(g.index+1)}
