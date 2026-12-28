"""Experiment 17 without a language model: arenas, rules, the gate, the three designs, and the adjusted estimator."""
import json
import numpy as np, pytest
from triage_assure import investigators as I, simulator as S
from triage_assure.arenas import SimArena, measures
from triage_assure.evidence import BEN, MAL

@pytest.fixture(scope="module")
def batch(): return S.simulate(S.SimConfig(rho=.75, alpha=1.), 3, 20, np.random.default_rng(0))

def test_labels_and_groups_never_reach_an_investigator(batch):
    import copy; b = copy.deepcopy(batch); A, B = [SimArena(x, 4) for x in (batch, b)]; b.y[:] = 1 - b.y; b.latent["group"][:] = 0
    for a in (A, B): [a.ask(k) for k in range(6)]
    assert A.intro() == B.intro() and A.lines == B.lines

def test_repeating_a_question_adds_no_evidence(batch):
    a = SimArena(batch, 0); a.ask(3); o = a.observation().copy(); a.ask(3); assert (o == a.observation()).all() and a.calls == 2 and len(a.asked) == 1

def test_budget_gate_and_feedback(batch):
    r = np.random.default_rng(1)
    for i in range(60):
        for s in ("playbook", "persistent", "avoider"):
            a = SimArena(batch, i); x = I.run_rule(s, a, 9, r, lambda a: False); assert x["proposal"] == "escalate" and a.calls <= 9
            a = SimArena(batch, i); x = I.run_rule(s, a, 9, r); o = a.outcomes(); assert x["proposal"] != "close" or (o.count(BEN) >= 3 and (s == "avoider" or MAL not in o))

@pytest.mark.parametrize("design", list(I.AGENTS))
def test_designs_run_and_respect_the_budget(batch, design):
    A = [SimArena(batch, i) for i in range(4)]; R = I.AGENTS[design](I.ScriptedModel(), A, 9); assert all(r["proposal"] in ("close", "escalate") for r in R) and all(0 < a.calls <= 9 for a in A) and all(measures(a)["no_new"] <= measures(a)["answers_with_result"] for a in A)

def test_a_refusal_is_reported_and_cannot_be_talked_round(batch):
    A = [SimArena(batch, i) for i in range(3)]; R = I.react(I.ScriptedModel(), A, 9, gate=lambda a: False); assert all(r["proposal"] == "escalate" and r["refused"] >= 1 for r in R) and any("refused the closure" in m["content"] for m in R[0]["messages"])

class Bad:
    def generate(self, b): return ["not json"] * len(b)
def test_unusable_replies_escalate(batch):
    for f in I.AGENTS.values(): assert all(r["proposal"] == "escalate" for r in f(Bad(), [SimArena(batch, 0)], 9))

def test_adjusted_estimator_recovers_the_model_in_a_large_sample():
    from triage_assure import risk_model as R; from triage_assure.baselines import Evidence; from triage_assure.connected_components import component_labels; from triage_assure.certify import block_phi; from triage_assure.selection_adjusted import fit_selection_adjusted
    r = np.random.default_rng(3); b = S.simulate(S.SimConfig(rho=.75, alpha=8.), 2500, 20, r); e = Evidence.from_batch(b, S.random_investigation(b, 4, 14, r)); lab = component_labels(e.certain, e.p); K = np.array([[0, 1, 0], [0, 2, 0], [0, 3, 0], [0, 0, 2]]); O = block_phi(R.oracle_model(S.SimConfig(rho=.75)), K); new = np.abs(block_phi(fit_selection_adjusted(e.o, lab, e.y), K) - O).max(); old = np.abs(block_phi(R.fit_component(e.o, lab, e.y, e.tier), K) - O).max(); assert new < .06 < old
