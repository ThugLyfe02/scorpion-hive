// Fixed policy library. All changes occur at completed wave boundaries.
export const DIRECTOR_POLICIES=Object.freeze({
 adaptive:Object.freeze({version:"adaptive-v1",relief:2,raiseDamage:0,raiseTicks:2400}),
 guardian:Object.freeze({version:"guardian-v1",relief:1,raiseDamage:0,raiseTicks:1500}),
 challenger:Object.freeze({version:"challenger-v1",relief:3,raiseDamage:1,raiseTicks:3000})
});
export function nextTier(mode,tier,damage,ticks){
 const p=DIRECTOR_POLICIES[mode];
 if(!p||!Number.isInteger(tier)||tier<0||tier>2||!Number.isInteger(damage)||damage<0||!Number.isInteger(ticks)||ticks<0)throw Error("Invalid director evidence");
 return damage>=p.relief?Math.max(0,tier-1):damage<=p.raiseDamage&&ticks<p.raiseTicks?Math.min(2,tier+1):tier;
}
