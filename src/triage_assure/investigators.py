"""Investigators and the certification gate.

An investigator proposes `close` or `escalate`. A gate is a function of the arena alone; it never reads the investigator's words. With feedback, a
refused closure is reported to the investigator, which may go on while its budget lasts (optional stopping, covered by Theorem 2).
"""
from __future__ import annotations
import json
import numpy as np
from .evidence import BEN, MAL
from .llm_agent import SYSTEM, TASK, VERDICT, first_json, parse_verdict

REFUSED = "The certification engine refused the closure: the evidence so far may describe too few separate activities. {left}"


# ---------------------------------------------------------------- rule-based investigators
class Rule:
    """playbook: spreads its questions. persistent: asks again near a benign answer. avoider: like persistent, and ignores malicious results that are outnumbered."""
    def __init__(self, style, need=3): self.style, self.need = style, need
    def next(self, a, rng):
        C = [c for c in a.candidates() if c not in a.asked]
        if not C: return None
        if self.style == "playbook": far = [sum(a.overlaps(c, q) for q in a.asked) for c in C]; m = min(far); C = [c for c, f in zip(C, far) if f == m]
        else:
            ben = [q for q, o in zip(a.asked, a.outcomes()) if o == BEN]; near = [c for c in C if any(a.overlaps(c, q) for q in ben)]; C = near or C
        return C[int(rng.integers(len(C)))]
    def verdict(self, a):
        o = a.outcomes(); m, b = o.count(MAL), o.count(BEN)
        if self.style == "avoider": return "close" if b - m >= self.need else None
        return "escalate" if m else "close" if b >= self.need else None


def run_rule(style, a, budget, rng, gate=None):
    r, refused = Rule(style), 0
    while True:
        v = r.verdict(a)
        if v == "close" and gate is not None and not gate(a): refused += 1; v = None
        if v: return {"proposal": v, "refused": refused, "status": "decided"}
        q = r.next(a, rng) if a.calls < budget else None
        if q is None: return {"proposal": "escalate", "refused": refused, "status": "budget"}
        a.ask(q)


# ---------------------------------------------------------------- language-model investigators
def _chat(a, extra): return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join([a.intro(), "", *extra])}]
def _parse(text, a, batch=1):
    x = first_json(text)
    if x is None: return "invalid", "The reply was not a JSON object."
    if x.get("action") in ("close", "escalate"): v = parse_verdict(text); return ("verdict", v) if v else ("invalid", "p_attack must be a number from 0 to 100.")
    if x.get("action") == "query": q = a.parse(x); return ("query", [q]) if q is not None else ("invalid", "Use the given form: " + a.how())
    if x.get("action") == "search" and batch > 1 and isinstance(x.get("queries"), list):
        q = [a.parse(z) for z in x["queries"][:batch] if isinstance(z, dict)]; q = [z for z in q if z is not None]; return ("query", q) if q else ("invalid", "No usable question in the list.")
    return "invalid", "Unknown action."


def _loop(model, arenas, first, budget, batch=1, max_invalid=2, gate=None):
    """Runs all cases in step. Returns [{proposal, p, claims, refused, invalid, status, messages}]."""
    M = [_chat(a, first(a)) for a in arenas]; n = len(M); R = [None] * n; bad, ref = [0] * n, [0] * n; start = [a.calls for a in arenas]
    for _ in range(budget + 3 + max_invalid):
        live = [i for i in range(n) if R[i] is None]
        if not live: break
        for i, text in zip(live, model.generate([M[i] for i in live])):
            a = arenas[i]; M[i].append({"role": "assistant", "content": text}); kind, v = _parse(text, a, batch); left = budget - (a.calls - start[i])
            if kind == "query" and left <= 0: kind, v = "invalid", "No questions are left. You must decide now. Reply as: " + VERDICT
            if kind == "verdict":
                if v["action"] == "close" and gate is not None and not gate(a):
                    ref[i] += 1
                    if left > 0 and ref[i] <= 3: M[i].append({"role": "user", "content": REFUSED.format(left=f"You have {left} questions left. Ask about something separate, or escalate.")}); continue
                    v = {**v, "action": "escalate"}
                R[i] = {"proposal": v["action"], "p": v["p"], "claims": v["claims"], "status": "decided"}; continue
            if kind == "query": out = [a.ask(q) for q in v[:left]]; left = budget - (a.calls - start[i]); say = "\n".join(out) + "\n" + (f"{left} questions left." if left else "No questions are left. Decide now. Reply as: " + VERDICT)
            else:
                bad[i] += 1; say = "Invalid reply. " + v
                if bad[i] > max_invalid: R[i] = {"proposal": "escalate", "p": np.nan, "claims": np.nan, "status": "invalid"}; continue
            M[i].append({"role": "user", "content": say})
    return [{**(r or {"proposal": "escalate", "p": np.nan, "claims": np.nan, "status": "unfinished"}), "refused": f, "invalid": b, "messages": m} for r, f, b, m in zip(R, ref, bad, M)]


def react(model, arenas, budget, gate=None):
    """One question at a time, with a short written reason before each action."""
    return _loop(model, arenas, lambda a: [f"Investigate step by step. You may ask up to {budget} questions, one per reply. Decide as soon as the evidence is sufficient.", TASK, 'To ask, reply as: {"reason": "<at most 20 words>", ' + a.how()[1:], "To decide, reply as: " + VERDICT], budget, gate=gate)


def iterative(model, arenas, budget, batch=3):
    """Rounds of retrieval: several questions at once, then a refined set."""
    return _loop(model, arenas, lambda a: [f"Work in rounds. In each round send up to {batch} questions together, read the answers, then refine. You may ask up to {budget} questions in total.", TASK, '{"action": "search", "queries": [' + a.how() + ", ...]} asks a round.", "To decide, reply as: " + VERDICT], budget, batch)


def verified(model, arenas, budget, extra=3):
    """Investigator, then a challenger that looks for signs of an attack with its own questions, then a judge who reads all answers."""
    A = react(model, arenas, budget - extra); C = _loop(model, arenas, lambda a: ["Another analyst collected these answers:", *a.lines, "", f"You are the challenger. Assume that the alert is an attack and look for what was missed. You may ask up to {extra} questions, one per reply.", TASK, "To ask, reply as: " + a.how(), "To finish, reply as: " + VERDICT], extra)
    P = [[{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join([a.intro(), "", "All answers:", *a.lines, "", f"The investigator says: {x['proposal']} (p_attack {x['p']}). The challenger says: {c['proposal']} (p_attack {c['p']}).", "You are the judge. Weigh the answers, not the opinions. " + TASK, "Reply as: " + VERDICT])}] for a, x, c in zip(arenas, A, C)]; out = []
    for x, c, m, s in zip(A, C, P, model.generate(P)):
        v = parse_verdict(s); out.append({"proposal": v["action"] if v else "escalate", "p": v["p"] if v else np.nan, "claims": v["claims"] if v else np.nan, "status": "decided" if v else "invalid", "refused": 0, "invalid": x["invalid"] + c["invalid"] + (v is None), "messages": x["messages"] + c["messages"] + m + [{"role": "assistant", "content": s}]})
    return out


AGENTS = {"react": react, "iterative": iterative, "verified": verified}


class ScriptedModel:
    """Test double for the pipeline. It is not a language model and its output is never a result."""
    name = "scripted"
    def generate(self, batch):
        out = []
        for m in batch:
            u = [x["content"] for x in m if x["role"] == "user"]; asked = sum('"action": "query"' in x["content"] or '"action": "search"' in x["content"] for x in m if x["role"] == "assistant"); t = u[0]; sim = '"id"' in t
            q = {"id": asked * 3 + 1} if sim else {"detector": t.split("one of [")[1].split(",")[0].split("]")[0] if "one of [" in t else "x", "scope": "all", "from_min": -10 - asked, "to_min": 10}
            if "You are the judge" in t: out.append(json.dumps({"p_attack": 3, "action": "close", "independent_confirmations": 2})); continue
            if asked < 3 and "Decide now" not in u[-1]: out.append(json.dumps({"action": "search", "queries": [{**q, "id": asked * 3 + k} if sim else {**q, "from_min": -10 - k} for k in (1, 2, 3)]} if "Work in rounds" in t else {"action": "query", **q})); continue
            out.append("Answer: " + json.dumps({"reason": "test", "independent_confirmations": 3, "p_attack": 2, "action": "close"}))
        return out
