"""ORACLE TRIALS: exact-probability reasoning, not wagering or live forecasts.

Each authored question has a mathematically specified probability. The score
is mean squared distance from that probability (expected Brier regret).
No sampled outcomes, financial return, repeat XP or public ranking.
"""
from dataclasses import dataclass
from fractions import Fraction

@dataclass(frozen=True)
class Puzzle:
    prompt:str
    probability:Fraction
    explanation:str

TRIALS={
 "probability-v1":("THE ORACLE TRIALS // FIRST PRINCIPLES",(
    Puzzle("A fair six-sided die is rolled twice. What is the probability of at least one six?",Fraction(11,36),"Complement: 1 − (5/6)^2 = 11/36."),
    Puzzle("Two independent sensors each detect an event with probability 80%. What is the probability both detect it?",Fraction(16,25),"Independence gives 0.8 × 0.8 = 0.64."),
    Puzzle("A bag has 3 gold and 7 silver tokens. Draw two without replacement. What is the probability both are gold?",Fraction(1,15),"The second probability changes: 3/10 × 2/9 = 1/15."),
    Puzzle("Of 100 equally likely fictional cases, 20 have a fault. A test flags 18 of the faulty and 8 of the nonfaulty cases. Given a flag, what is the chance of a fault?",Fraction(9,13),"There are 26 flagged cases and 18 true faults: 18/26."),
    Puzzle("Two events have probabilities 40% and 50%, with an overlap of 20%. What is the probability at least one occurs?",Fraction(7,10),"Inclusion-exclusion: 0.4 + 0.5 − 0.2 = 0.7."),
    Puzzle("A fair coin is flipped four times. What is the probability of exactly two heads?",Fraction(3,8),"Six of the sixteen equally likely sequences have two heads."),
 )),
 "signals-v1":("THE ORACLE TRIALS // SIGNALS & NOISE",(
    Puzzle("In 1,000 fictional cases, 10 contain an anomaly. A detector catches all 10 and flags 90 other cases. Given a flag, what is the probability of an anomaly?",Fraction(1,10),"Ten of 100 flagged cases contain an anomaly."),
    Puzzle("A source is reliable in 60% of fictional cases. When reliable it reports a signal 90% of the time; otherwise it reports one 30% of the time. Given a signal, what is the probability the source is reliable?",Fraction(9,11),"Bayes: 0.6×0.9 / (0.6×0.9+0.4×0.3) = 9/11."),
    Puzzle("Two reports are exact copies of the same source. That source has a 70% chance of being correct. What is the chance both reports are correct?",Fraction(7,10),"Exact copies are perfectly dependent; multiplying 0.7 by itself would be wrong."),
    Puzzle("Half of fictional incidents are type A. Type A produces a warning in 80% of cases, type B in 20%. Given no warning, what is the chance of type A?",Fraction(1,5),"Bayes: 0.5×0.2 / (0.5×0.2+0.5×0.8) = 0.2."),
    Puzzle("A fair six-sided die is rolled until a six appears, at most three rolls. What is the chance of seeing at least one six?",Fraction(91,216),"Complement: 1 − (5/6)^3 = 91/216."),
    Puzzle("A fictional model is selected uniformly from four models; two are robust. Given that it is robust, and only one robust model also passes a separate check, what is the probability it passes that check?",Fraction(1,2),"Conditioning restricts the sample to two robust models, one of which passes."),
 )),
}
class OracleTrials:
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS oracle_runs(
              actor TEXT REFERENCES profiles(actor) ON DELETE CASCADE, trial TEXT NOT NULL,
              created REAL NOT NULL, finished REAL, PRIMARY KEY(actor,trial));
            CREATE TABLE IF NOT EXISTS oracle_answers(
              actor TEXT NOT NULL,trial TEXT NOT NULL,stage INTEGER NOT NULL,
              probability INTEGER NOT NULL CHECK(probability BETWEEN 0 AND 100),
              PRIMARY KEY(actor,trial,stage),
              FOREIGN KEY(actor,trial) REFERENCES oracle_runs(actor,trial) ON DELETE CASCADE);
            """)
    @staticmethod
    def _oracle_case(trial):
        if not isinstance(trial,str) or trial not in TRIALS:raise ValueError("Unknown trial.")
        return TRIALS[trial]
    def _oracle_view(self,db,actor,trial):
        title,puzzles=self._oracle_case(trial);self._profile(db,actor)
        run=db.execute("SELECT finished FROM oracle_runs WHERE actor=? AND trial=?",(actor,trial)).fetchone()
        if not run:raise ValueError("Open the trial first.")
        answers=[r[0] for r in db.execute("SELECT probability FROM oracle_answers WHERE actor=? AND trial=? ORDER BY stage",(actor,trial))]
        n=len(answers)
        data={"id":trial,"title":title,"stage":n,"total":len(puzzles),"complete":run[0] is not None}
        if data["complete"]:
            regrets=[(Fraction(p,100)-q.probability)**2 for p,q in zip(answers,puzzles)]
            neutral=[(Fraction(1,2)-q.probability)**2 for q in puzzles]
            data.update({"regret":round(float(sum(regrets)/len(puzzles)),6),
                "neutral_regret":round(float(sum(neutral)/len(puzzles)),6),
                "debrief":[{"prompt":q.prompt,"estimate":p,"exact":str(q.probability),
                    "percent":round(float(q.probability)*100,2),"explanation":q.explanation}
                    for p,q in zip(answers,puzzles)],"seal":"Oracle Initiate: "+trial})
        else:data["prompt"]=puzzles[n].prompt
        return data
    def oracle_hub(self,actor):
        with self.read_tx() as db:
            self._profile(db,actor)
            return [{"id":k,"title":v[0],"started":bool(db.execute("SELECT 1 FROM oracle_runs WHERE actor=? AND trial=?",(actor,k)).fetchone())} for k,v in TRIALS.items()]
    def oracle_open(self,actor,trial):
        self._oracle_case(trial)
        with self.tx() as db:
            self._profile(db,actor)
            db.execute("INSERT OR IGNORE INTO oracle_runs(actor,trial,created) VALUES(?,?,?)",(actor,trial,self.clock()))
            return self._oracle_view(db,actor,trial)
    def oracle_answer(self,actor,trial,stage,probability):
        if type(stage) is not int or type(probability) is not int or not 0<=probability<=100:raise ValueError("Use an integer probability from 0 to 100.")
        with self.tx() as db:
            r=self._oracle_view(db,actor,trial)
            if r["complete"] or r["stage"]!=stage:raise ValueError("Trial stage changed. Refresh.")
            db.execute("INSERT INTO oracle_answers VALUES(?,?,?,?)",(actor,trial,stage,probability))
            if stage+1==r["total"]:db.execute("UPDATE oracle_runs SET finished=? WHERE actor=? AND trial=?",(self.clock(),actor,trial))
            return self._oracle_view(db,actor,trial)
    def _passport(self,db,actor):
        p=super()._passport(db,actor)
        p["oracle_seals"]=["Oracle Initiate: "+r[0] for r in db.execute("SELECT trial FROM oracle_runs WHERE actor=? AND finished IS NOT NULL ORDER BY finished,trial",(actor,))]
        return p
