"""Matched forecasting benchmarks and independent provenance lookup."""
from .linked import Linked
from .provenance import verify_delivery

class Research(Linked):
    def __init__(self,path,clock=None):
        super().__init__(path,clock)
        with self.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS model_forecasts(
              question TEXT PRIMARY KEY REFERENCES questions(id), probability INTEGER NOT NULL CHECK(probability BETWEEN 0 AND 100),
              model TEXT NOT NULL, artifact TEXT NOT NULL, occurred REAL NOT NULL)""")

    def model_forecast(self,question,probability,model,artifact):
        """Operator-attested external model output, not inferred by this method."""
        if type(probability)is not int or not 0<=probability<=100 or not 1<=len(model.strip())<=80:
            raise ValueError("Invalid model forecast.")
        self._url(artifact)
        with self.tx() as db:
            q=db.execute("SELECT closes,outcome FROM questions WHERE id=?",(question,)).fetchone()
            if not q or q["outcome"] is not None or self.clock()>=q["closes"]:raise ValueError("Forecast must be recorded before close.")
            if db.execute("SELECT 1 FROM model_forecasts WHERE question=?",(question,)).fetchone():raise ValueError("Benchmark is locked.")
            db.execute("INSERT INTO model_forecasts VALUES(?,?,?,?,?)",(question,probability,model.strip(),artifact,self.clock()))

    def parallax(self):
        """Same events, matched participants. External model identity is attested, not verified."""
        with self.read_tx() as db:
            rows=db.execute("""SELECT q.outcome,m.probability/100.0 model,m.model,
                AVG(f.probability)/100.0 crowd,AVG((f.probability/100.0-q.outcome)*(f.probability/100.0-q.outcome)) human
                FROM questions q JOIN model_forecasts m ON m.question=q.id JOIN forecasts f ON f.question=q.id
                WHERE q.outcome IS NOT NULL GROUP BY q.id HAVING COUNT(*)>=5""").fetchall()
            models={r["model"] for r in rows}
            if len(rows)<5 or len(models)!=1:return {"events":len(rows),"comparable":False}
            n=len(rows)
            return {"events":n,"comparable":True,"model":next(iter(models)),
                "model_brier":sum((r["model"]-r["outcome"])**2 for r in rows)/n,
                "crowd_brier":sum((r["crowd"]-r["outcome"])**2 for r in rows)/n,
                "human_brier":sum(r["human"] for r in rows)/n,"baseline_brier":0.25}

    def delivery_verification(self,feedback,fetch):
        with self.read_tx() as db:
            row=db.execute("SELECT * FROM delivery WHERE feedback=?",(feedback,)).fetchone()
            if not row:raise ValueError("No delivery record.")
            data=dict(row)
        return verify_delivery(data,fetch)
