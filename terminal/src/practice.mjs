import {initial,choose} from "./scenario.mjs";

// Session-only educational data. No authority over member scores or the backend.
export function newPractice(scenario){
 return {scenario:initial(scenario),trail:[],outcomes:[],answers:{}};
}
export function decide(catalog,session,choice){
 const old=session.scenario;
 const next=choose(catalog,old,choice);
 const trail=[...session.trail,{from:old.node,to:next.node,label:catalog.nodes[old.node].choices[choice].label,risk:next.risk-old.risk}];
 const completed=!catalog.nodes[next.node].choices;
 return {...session,scenario:next,trail,outcomes:completed?[...session.outcomes.slice(-19),{node:next.node,risk:next.risk}]:session.outcomes};
}
export function resetScenario(catalog,session){return {...session,scenario:initial(catalog),trail:[]}}
export function answerTransfer(catalog,session,id,answer){
 const q=catalog.find(x=>x.id===id);
 if(!q||!Number.isInteger(answer)||answer<0||answer>=q.choices.length)throw Error("Invalid practice answer");
 if(Object.hasOwn(session.answers,id))return session;
 return {...session,answers:{...session.answers,[id]:answer===q.answer}};
}
export function summary(session){
 const answers=Object.values(session.answers);
 return {runs:session.outcomes.length,uniqueEndings:new Set(session.outcomes.map(x=>x.node)).size,
  bestRisk:session.outcomes.length?Math.min(...session.outcomes.map(x=>x.risk)):null,
  transferCompleted:answers.length,transferCorrect:answers.filter(Boolean).length};
}
export function receipt(session){
 return {schema:"scorpion-practice-v1",mode:"unverified-local-practice",summary:summary(session),
  outcomes:session.outcomes.map(x=>({...x})),answers:{...session.answers}};
}
