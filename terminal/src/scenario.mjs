// This engine consumes the canonical Python catalog. No independent copy of the scenario.
export function initial(scenario){return {node:scenario.start,risk:0,revision:0}}
export function choose(scenario,state,choice){
 const node=scenario.nodes[state.node];
 if(!node||!Number.isInteger(choice)||!node.choices||choice<0||choice>=node.choices.length)throw Error("Invalid decision");
 const selected=node.choices[choice];
 if(!scenario.nodes[selected.next])throw Error("Invalid catalog edge");
 return {node:selected.next,risk:state.risk+selected.risk,revision:state.revision+1};
}
