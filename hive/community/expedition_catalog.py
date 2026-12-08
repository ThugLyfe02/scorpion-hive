"""Immutable, fictional cooperative mystery episodes. Never rewrite a released ID."""
from dataclasses import dataclass

ROLES=("Signal Analyst","Evidence Architect","Risk Sentinel")

@dataclass(frozen=True)
class Chapter:
    title:str
    briefing:str
    clues:tuple[str,str,str]
    choices:tuple[str,str,str]
    answer:int
    outcomes:tuple[str,str,str]

@dataclass(frozen=True)
class Episode:
    title:str
    teaser:str
    seal:str
    chapters:tuple[Chapter,...]

EPISODES={
 "fracture-v1":Episode("THE FRACTURE","03:17 // A fictional exchange has gone silent. Three analysts hold pieces of the explanation.","Fracture Archivist",(
    Chapter("01 // The silent exchange",
      "A fictional venue's public dashboard is frozen, but a circulating screenshot claims that prices are moving normally. Your crew has to decide what to trust.",
      ("The screenshot's timestamp is 14 minutes older than the incident.","Two supposedly independent reports both link to the same screenshot.","The venue's alternate status feed has not confirmed execution availability."),
      ("Trust the screenshot","Verify independent, timestamped sources","Treat repeated posts as confirmation"),1,
      ("The team carried an unverified picture forward. Its timeline is fragile.","The team recovered a trustworthy event timeline.","The apparent consensus was an echo, not independent evidence.")),
    Chapter("02 // The invisible exit",
      "The recovered fictional record shows a model with excellent historical returns. An unusual gap appears between the quoted price and executable depth.",
      ("Displayed depth is only 10% of the normal value.","The original model assumed every hypothetical order filled at midpoint.","Several venues report widened spreads; the screenshot only shows the last price."),
      ("Stress executable prices and available depth","Assume the same historical fill rate","Ignore execution assumptions and inspect chart colors"),0,
      ("The crew separated a quoted price from an executable assumption.","The apparent performance depends on an unsupported fill assumption.","The visualization was not the source of the defect.")),
    Chapter("03 // The future file",
      "One final document appears in the fictional archive. It is a revised economic report. The timeline claims the report was available before the original decision.",
      ("The revision was published three days after the decision.","The initial release remains in the time-stamped archive.","The model's feature table lacks an availability timestamp."),
      ("Use the latest revision","Use whichever version improves the result","Rebuild the replay from point-in-time records"),2,
      ("The crew preserved future information leakage.","Optimizing the record after the fact contaminated the experiment.","The archive now preserves only evidence available at each decision.")),
 )),
 "phantom-v1":Episode("PHANTOM PROTOCOL","A fictional intelligence council has unanimously endorsed a claim. Find the hidden dependency before the report is released.","Phantom Decoder",(
    Chapter("01 // The unanimous council",
      "Three fictional AI reports agree on an extraordinary claim. The source ledger looks convincing until you trace the references.",
      ("All three reports used the same base model.","Two citations resolve to the same original author.","One source has not been inspected at all."),
      ("Count three independent confirmations","Trace sources and seek genuinely independent evidence","Publish because confidence is high"),1,
      ("The council's agreement was correlated.","The team distinguished agreement from corroboration.","Confidence alone cannot establish the underlying fact.")),
    Chapter("02 // The vanishing edge",
      "A fictional experimental result appears exceptional. The council has tested thousands of variants but disclosed only the highest score.",
      ("No frozen evaluation partition was used.","The report excludes unsuccessful variants.","A later evaluation reused the same inputs used for selection."),
      ("Require a separate frozen evaluation and report the search","Increase the number of variants until one wins","Report the winner without the search history"),0,
      ("The crew exposed selection bias and established a cleaner comparison.","More searching amplified the selection problem.","The missing denominator made the claim misleading.")),
    Chapter("03 // The broken assumption",
      "A foundational claim is withdrawn by its original author. Three downstream analyses depend on it, including the council's most celebrated finding.",
      ("The dependency graph links the withdrawal to all three findings.","One unrelated finding has separate independent evidence.","A cached summary still quotes the withdrawn claim as verified."),
      ("Preserve every finding for consistency","Delete the entire archive","Invalidate descendants and reassess while retaining unrelated evidence"),2,
      ("The archive still contains conclusions with an invalidated foundation.","The team discarded unrelated valid evidence.","The team preserved history while marking affected conclusions for reassessment.")),
 )),
 "eclipse-v1":Episode("ECLIPSE DIRECTIVE","A fictional research station is losing compute capacity during a high-priority investigation. Keep evidence and systems intact.","Eclipse Guardian",(
    Chapter("01 // The resource eclipse",
      "A fictional analysis service is running a large experiment while interactive requests stall.",
      ("The interactive queue has rising p95 latency.","Research workers are using the same CPU pool.","The batch experiment has no execution deadline."),
      ("Allocate separate bounded research capacity","Raise research concurrency without limits","Disable interactive services"),0,
      ("The team protected interactive capacity and bounded the experiment.","The queue grew under uncontrolled contention.","The service lost its primary mission.")),
    Chapter("02 // The false recovery",
      "The service crashes and a watchdog prepares to restart it. A research job had been marked running just before the crash.",
      ("A completed external side effect is not confirmed.","The job's prior execution lease may be stale.","The database contains a durable but incomplete job record."),
      ("Automatically replay all operations","Reconcile durable state and fence stale execution","Mark the job completed without evidence"),1,
      ("Blind replay risks repeating a side effect.","The crew separated recovery from uncertain execution.","The completion record would be false.")),
    Chapter("03 // The last checkpoint",
      "The team has a backup and a candidate software version. The easiest path is to overwrite the active database and hope.",
      ("The backup checksum exists but no restore was rehearsed.","The candidate introduces an additive schema change.","The old version's compatibility has not been verified."),
      ("Overwrite the database immediately","Skip recovery testing because CI passed","Rehearse restoration in isolation and verify compatibility"),2,
      ("A recovery assumption became a new failure mode.","CI did not establish actual restore readiness.","The team created evidence before touching the live system.")),
 )),
}

# Fictional mathematical escape room, using the existing crew transaction engine.
EPISODES["heist-v1"]=Episode("THE HEIST","A fictional archive sealed itself after a bad proof. Reconstruct three mathematical keys with your crew.","Archive Locksmith",(
 Chapter("01 // The probability lock","The lock requires the probability of at least one six in two independent fair die rolls.",
   ("A die misses six with probability 5/6.","The two rolls are independent.","The lock wants the complement of no six."),
   ("1/6","11/36","1/3"),1,
   ("One roll is not two rolls.","The complement calculation unlocks the chamber.","Adding the probabilities double-counts two sixes.")),
 Chapter("02 // The corrupted ledger","A fictional account of 100 research units loses 40%. What percentage increase from its new value restores 100?",
   ("The remaining amount is 60 units.","The missing amount is 40 units.","The denominator must be the current amount."),
   ("40%","60%","66⅔%"),2,
   ("The original denominator was incorrectly retained.","Sixty percent of sixty is only thirty-six.","Forty divided by sixty gives two-thirds.")),
 Chapter("03 // The dependency door","Three archives contain 12, 18 and 30 records. The door opens when all three complete their respective repeating checks together for the first time.",
   ("Use the least common multiple, not the sum.","12 = 2² × 3; 18 = 2 × 3².","30 = 2 × 3 × 5; take the maximum prime exponents."),
   ("180","60","360"),0,
   ("2² × 3² × 5 = 180. The archive opens.","Sixty is not divisible by eighteen.","Three hundred sixty works later but is not the first common multiple.")),
))
