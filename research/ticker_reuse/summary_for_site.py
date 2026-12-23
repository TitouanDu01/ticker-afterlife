"""Puts the results of the experiments in one small file for the site, and writes the examples of guessed tickers.

    python research/ticker_reuse/summary_for_site.py       -> site/experiments.json, examples_match.json
"""
from __future__ import annotations

import json
import re

import pandas as pd

import experiments as ex
import matchmaker as mm

SITE = mm.ROOT / "site" / "experiments.json"
EXAMPLES = ex.HERE / "examples_match.json"
# known companies, chosen by hand to show good and bad guesses; the scores are read from the table
SHOWN = ["FITBIT", "Beam Therapeutics", "Freshworks", "DROPBOX", "Manchester United", "Keysight", "BETA Technologies", "WEIBO", "Marquee Raine",
         "Churchill Capital Corp XI", "BLACKLINE", "American Renal"]
PLAIN = {
    "First model": "The letters of the ticker, its past holders, how long it has been free.",
    "unicorns": "Private companies worth more than a billion dollars, listed on Wikipedia at that date, whose name fits.",
    "Form D": "Private companies that raise money (SEC Form D) and whose name fits.",
    "taste": "Does the ticker look like those that funds and companies chose in the last two years?",
    "neighbours": "New tickers of the last year that differ by one letter, or start the same way.",
    "words": "Does the ticker start a common English word, or give its consonants?",
    "themes": "Words that are frequent in the names of new listings, like AI or Bitcoin.",
    "counter": "Does the old stock still trade over the counter under this ticker?",
    "registrants": "How many companies with a first public report have a name that starts like the ticker.",
    "names of new companies": "A second model reads the name of each company about to list and guesses which free ticker it will choose.",
    "names of new funds": "The same, with the names of funds in preparation.",
    "All the groups that passed alone": "Only the ideas that helped alone, together.",
    "All the groups": "Every idea at once, even the one that did not help alone. The score is a little higher, but not in four periods out of five.",
    "Boosted trees (XGBoost)": "Many small decision trees, each one corrects the errors of those before it.",
    "Logistic regression": "A weighted sum of the variables. The simplest model.",
    "Random forest": "The mean of 300 big trees that do not see the same rows.",
    "Extra trees": "Like the random forest, with cuts drawn at random.",
    "Boosted trees (LightGBM)": "Another program for boosted trees.",
    "Neural network that reads the letters": "Small network that reads the ticker letter by letter, next to the other variables.",
    "Trained to rank the first 100": "The trees learn the order of the list, not a chance.",
    "Trained on 12 months instead of 3": "Four times more tickers taken to learn from, but not the same question.",
    "Recent years count more": "The weight of a year is divided by e every five years.",
    "Only the last 8 years": "The older years are left out.",
    "One model for funds, one for companies": "Two models, and their chances are added.",
    "Deeper trees": "Trees that combine more variables, held back by more regularisation.",
    "Smaller trees": "Twice as many trees that combine two variables at most.",
    "Mean of the ranks, best 3": "The three best techniques vote.",
    "Mean of the ranks, best 5": "The five best techniques vote.",
    "Mean of the ranks, all": "All the techniques vote.",
}
LABEL = {"taste": "Letters newcomers like", "neighbours": "Tickers one letter away", "words": "Starts of English words", "themes": "Words of the moment",
         "counter": "Still trading over the counter", "registrants": "Counting the newcomers", "names of new companies": "Reading the names of newcomers",
         "names of new funds": "Reading the names of new funds", "Form D": "Companies raising private money", "unicorns": "Unicorns"}


def key(name: str) -> str:
    return re.sub(r"^\+ |^then ", "", name).split(":")[0]


def line(x: dict, against: dict, kept: bool) -> dict:
    k = key(x["name"])
    return {"name": LABEL.get(k, k), "plain": PLAIN[k], "auc": x["auc"], "gain": round(x["auc"] - against["auc"], 3), "top400": x["top400"],
            "kept": kept, "folds": [round(f["auc"], 3) for f in x["folds"].values()]}


def guesses() -> list[dict]:
    """For each company shown: the five tickers with the most chances among those its name can give, and the real one."""
    s = pd.read_parquet(mm.PAIRS, filters=[("kind", "==", "company")])
    s = s[s["day"].dt.year.eq(s["year"] - 1) & s["choice"]]
    out = []
    for name in SHOWN:
        g = s[s["name"].str.startswith(name)]
        g = g[g["key"].isin(g.loc[g["taken"], "key"])]
        if g.empty:
            continue
        g = g[g["key"].eq(g["key"].iloc[0])].sort_values("p", ascending=False).reset_index(drop=True)
        real = g[g["taken"]].iloc[0]
        out.append({"company": g["name"].iloc[0], "taken": real["ticker"], "day": str(real["listed"].date()), "place": int(real.name) + 1, "choices": len(g),
                    "guesses": [[r.ticker, round(float(r.p / g["p"].sum()), 3)] for r in g.head(5).itertuples()]})
    return out


def main() -> None:
    res, test, name = ex.load(), json.loads((ex.HERE / "results_test.json").read_text(encoding="utf-8")), json.loads(mm.CHECK.read_text(encoding="utf-8"))["company"]
    base, groups = res["variables"][0], set(ex.kept(res["variables"]))
    choice = json.loads((ex.HERE / "choice.json").read_text(encoding="utf-8"))
    variables = [line(x, base, key(x["name"]) in groups | {"First model", "All the groups that passed alone"}) for x in res["variables"]]
    trees = next(x for x in res["techniques"] if x["name"] == "Boosted trees (XGBoost)")
    techniques = [line(x, trees, x is trees) for x in res["techniques"] + res["blend"]]
    for x, shown in zip(res["techniques"] + res["blend"], techniques):
        if ex.passes(x, trees):
            shown["plain"] += f" It passes the rule by {shown['gain']:.3f}. It was not taken: the same model trained with another seed can move by more than that."
    examples = guesses()
    EXAMPLES.write_text(json.dumps([{"company": e["company"], "ticker taken": e["taken"], "place of the right one": e["place"], "choices": e["choices"],
                                     "first guesses": ", ".join(t for t, _ in e["guesses"][:3])} for e in examples], indent=1), encoding="utf-8")
    sets = {s["name"]: s for s in test["sets"]}
    after = next(s for s in test["sets"] if s["chosen"])
    keep = ("auc", "top100", "top400")
    SITE.write_text(json.dumps({
        "rule": "An idea is kept when it raises both the AUC and the number of tickers taken in the first 400, and wins in at least four periods out of five.",
        "folds": res["folds"], "steps": [{"label": LABEL.get(key(x["name"]), key(x["name"])), "auc": x["auc"], "top400": x["top400"]} for x in res["steps"]],
        "variables": variables, "techniques": techniques, "failed": json.loads((ex.HERE / "failed.json").read_text(encoding="utf-8")),
        "guess": {"n": name["newcomers_that_took_a_free_ticker"], "choices": round(name["median_choices"]), "first": name["first"], "first5": name["first_5"], "readable": name["readable"], "examples": examples},
        "test": {"before": {k: sets["With unicorns"][k] for k in keep}, "after": {k: after[k] for k in keep}},
        "settings": choice["hp"]}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(len(variables), "groups,", len(techniques), "techniques,", len(examples), "examples")


if __name__ == "__main__":
    main()
