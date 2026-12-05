"""Immutable educational challenge versions; never modify a published ID."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Mission:
    id: str
    title: str
    division: str
    prompt: str
    choices: tuple[str, str, str]
    answer: int
    explanation: str
    points: int = 100

DIVISIONS = ("initiate", "talon", "synapse", "forge", "argus")
MISSIONS = (
    Mission("risk-001-v1", "The hidden drawdown", "initiate",
        "A hypothetical portfolio falls 50%. What gain is needed to regain its starting value?",
        ("50%", "100%", "25%"), 1,
        "A fall from 100 to 50 requires a gain of 50 on a base of 50, or 100%."),
    Mission("chronos-001-v1", "CHRONOS: liquidity shock", "talon",
        "Fictional replay: quoted spreads triple and depth collapses. A backtest assumes fills at mid-price. Which assumption needs review first?",
        ("Historical ticker names", "Chart colors", "Execution costs and fill feasibility"), 2,
        "The mid-price is not necessarily executable. Stress spread, depth and slippage assumptions."),
    Mission("mirage-001-v1", "MIRAGE: impossible backtest", "synapse",
        "A strategy uses the day's closing price to decide an order placed at that day's open. What is the defect?",
        ("Look-ahead leakage", "Too few chart indicators", "Excessive diversification"), 0,
        "The closing price was unavailable at order time. Use point-in-time inputs and chronological evaluation."),
    Mission("forge-001-v1", "FORGE: reproducible failure", "forge",
        "A dashboard sometimes crashes after a filter change. What evidence most strengthens a proposed fix?",
        ("More lines of code", "A failing test that passes after the fix", "A screenshot of the new logo"), 1,
        "A minimal reproducible regression test distinguishes a real fix from cosmetic changes."),
    Mission("argus-001-v1", "ARGUS: conflicting claims", "argus",
        "Two posts repeat the same unverified claim. What should you do before treating it as fact?",
        ("Count them as independent confirmations", "Use the more popular post", "Trace the original evidence and seek independent corroboration"), 2,
        "Repetition is not independent evidence. Record provenance, timing and uncertainty."),
    Mission("arena-001-v1", "ARENA: challenge the machine", "synapse",
        "A fictional AI claims a 90% win rate proves a strategy is profitable. Which counterexample refutes that conclusion?",
        ("Nine gains of $1 and one loss of $20", "Nine gains of $10 and one loss of $1", "Ten gains of $1"), 0,
        "Nine dollars of gains minus twenty dollars of losses is negative eleven. Win rate alone ignores payoff magnitude."),
    Mission("chronos-002-v1", "CHRONOS: information clock", "talon",
        "Fictional replay: a revised economic release is published a month later. What should a historical simulation use?",
        ("Latest revised values", "Only the data available at the simulated time", "The highest reported value"), 1,
        "Point-in-time data prevents future revisions from leaking into historical decisions."),
    Mission("oracle-001-v1", "ORACLE: probability calibration", "initiate",
        "Across many comparable events forecast at 70%, what is consistent with good calibration?",
        ("About 70% occur", "Every event occurs", "Exactly half occur"), 0,
        "Calibration concerns frequencies across comparable forecasts, not certainty about an individual event."),
)
BY_ID = {m.id: m for m in MISSIONS}
