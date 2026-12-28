"""Experiment 17: investigators with and without a certification layer, on simulated telemetry and on real alerts.

  python experiments/run_experiment17.py --rules         rule-based investigators (CPU, minutes)
  python experiments/run_experiment17.py --llm           language-model investigators (GPU, resumable)
  python experiments/run_experiment17.py --llm --stub    rehearsal with a scripted test double; writes outside results/
"""
import argparse, json, os, pathlib, subprocess, sys, time, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from scipy.special import logit
from triage_assure import investigators as I, llm_agent as L, simulator as S
from triage_assure.arenas import RealArena, SimArena, measures
from triage_assure.baselines import Evidence, _sk, fit_component, fit_parameter_set
from triage_assure.certify import Certificate
from triage_assure.checkpoint import Store, hours_left, run_jobs
from triage_assure.connected_components import component_labels, design
from triage_assure.evidence import BEN
import run_experiment7 as X7, run_experiment8 as X8
CFG = json.loads((ROOT / "configs/experiment17.json").read_text()); TAU, BUD, PER = CFG["tau"], CFG["budget"], CFG["alerts_per_campaign"]; SM, RL = CFG["simulated"], CFG["real"]; LT = logit(TAU)
rng_of = lambda *k: np.random.default_rng(zlib.crc32(repr((CFG["seed"], *k)).encode()))


class Certifier:
    """Everything is learned from training investigations. `check` sees the recorded answers only."""
    def __init__(self, t, clusters, rng): b = fit_component(t.o, component_labels(t.certain, t.p), t.y, t.tier); self.base, self.one, self.many, self.g = b, Certificate([b]), Certificate(fit_parameter_set(t, clusters, b, rng, 19)), _sk("lr", design(t.f, "M0"), t.y)
    def logits(self, e): return {"M0": self.g(design(e.f, "M0")), "All possible links": self.base.posterior_logit(np.where(e.o == 3, -1, e.o), component_labels(e.upper | e.certain, e.p), e.tier), "RCC": self.one.bound(e), "RCC+": self.many.bound(e)}
    def gate(self, evidence): return lambda a: BEN in a.outcomes() and bool(self.many.bound(evidence([a]))[0] <= LT)


def sim_evidence(A):
    b = A[0].b; i = np.array([a.i for a in A]); m = b.meta; s = S.Batch(b.y[i], b.campaign[i], b.outcome[i], m.subset(i), b.tier, b.cost, {}); return Evidence.from_batch(s, np.stack([a.observation() for a in A]))
def real_evidence(A): return X7.pack([a.item() for a in A])


def sim_certifier(rep):
    rng = rng_of("sim", "train", rep); b = S.simulate(S.SimConfig(rho=SM["rho"], alpha=8.), SM["train_campaigns"], PER, rng); t = Evidence.from_batch(b, S.random_investigation(b, 4, 14, rng)); return Certifier(t, b.campaign, rng)


def real_setup():
    envs = X8.load(); D = {n: X7.build(n, np.random.default_rng(zlib.crc32(repr((X7.CFG["seed"], n)).encode())))["fit"] for n in envs}; fold = {}
    for n in envs:
        cl = sorted({x[3] for x in D[n]}); att = {x[3] for x in D[n] if x[2]}; r = rng_of(n, "folds")
        for has in (True, False): fold.update({c: k % RL["folds"] for k, c in enumerate(r.permutation([c for c in cl if (c in att) == has]))})
    return envs, D, fold


def real_certifiers(D, fold, n):
    """{(source, fold): Certifier}; `own` is trained on the other fold of the same environment."""
    def fit(T, *k): return Certifier(X7.pack([x[:3] for x in T]), np.unique([x[3] for x in T], return_inverse=True)[1], rng_of(n, *k)) if len({x[2] for x in T}) == 2 else None
    o = fit([x for m in D if m != n for x in D[m]], "other"); return {("other environments", f): o for f in range(RL["folds"])} | {("same environment", f): fit([x for x in D[n] if fold[x[3]] != f], "own", f) for f in range(RL["folds"])}


def rows(arena, who, model, A, res, cert, source, evidence, extra):
    """One row per case and certifier. The gate is applied to the final proposal."""
    q = cert.logits(evidence(A)) if cert else {}; ben = np.array([BEN in a.outcomes() for a in A]); prop = np.array([r["proposal"] == "close" for r in res]); out = []
    base = [{"arena": arena, "investigator": who, "model": model, "trained_on": source, "case": int(a.i), "y": a.y, "proposed": int(p), "refused": r["refused"], "status": r["status"], "p": r.get("p", np.nan), "claims": r.get("claims", np.nan), "invalid": r.get("invalid", 0), **measures(a), **{k: v[j] for k, v in extra.items()}} for j, (a, p, r) in enumerate(zip(A, prop, res))]
    for c, ok in {"none": np.ones(len(A), bool), **{k: (v <= LT) & ben for k, v in q.items()}}.items(): out += [{**b, "certifier": c, "closed": int(p and k)} for b, p, k in zip(base, prop, ok)]
    return out


def rules_sim(rep):
    c = sim_certifier(rep); b = S.simulate(S.SimConfig(rho=SM["rho"], alpha=SM["alpha"]), SM["rule_campaigns"], PER, rng_of("sim", "test", rep)); out = []; g = c.gate(sim_evidence)
    for s in CFG["rule_based"]:
        for fb in (False, True) if s != "avoider" else (False, True):
            r = rng_of("sim", s, rep); A = [SimArena(b, i) for i in range(len(b))]; res = [I.run_rule(s, a, BUD, r, g if fb else None) for a in A]; out += rows("simulated", s + (" with feedback" if fb else ""), "rules", A, res, c, "simulator", sim_evidence, {"unit": [int(x) + 1000 * rep for x in b.campaign]})
    return out


def rules_real(n):
    envs, D, fold = real_setup(); e = envs[n]; C = real_certifiers(D, fold, n); idx = X7.A.sample_cases(e, X7.CFG["benign_per_attack_case"], np.random.default_rng(zlib.crc32(repr((X7.CFG["seed"], n)).encode()))); out = []; cl = [X8.cluster(e, i) for i in idx]; f = [fold.get(c, 0) for c in cl]
    for s in CFG["rule_based"]:
        for src in ("other environments", "same environment"):
            for k in range(RL["folds"]):
                j = [i for i, x in zip(idx, f) if x == k]; c = C[(src, k)]
                if c is None or not j: continue
                for fb in (False, True):
                    r = rng_of(n, s, k); A = [RealArena(e, i, X7.CFG["windows_seconds"]) for i in j]; res = [I.run_rule(s, a, BUD, r, c.gate(real_evidence) if fb else None) for a in A]; out += rows(n, s + (" with feedback" if fb else ""), "rules", A, res, c, src, real_evidence, {"unit": [X8.cluster(e, i) for i in j]})
    return out


# ---------------------------------------------------------------- language models
def llm_jobs():
    c = [("sim", tuple(range(k, min(k + CFG["batch"], SM["llm_cases"])))) for k in range(0, SM["llm_cases"], CFG["batch"])] + [("real", n, k) for n in X8.ENVS for k in range(0, RL["llm_cases_per_environment"], CFG["batch"])]; return [(d, *x) for d in (*CFG["language_models"], "react with feedback") for x in c]


class World:
    """Test cases for the language models, the same for every model and design."""
    def __init__(self):
        self.b = S.simulate(S.SimConfig(rho=SM["rho"], alpha=SM["alpha"]), SM["llm_cases"] // PER, PER, rng_of("sim", "llm")); self.cs = sim_certifier("llm"); self.envs, self.D, self.fold = real_setup(); self.items = {}; self.cr = {}
        for n, e in self.envs.items():
            r = rng_of(n, "llm"); i = r.permutation(X7.A.sample_cases(e, X7.CFG["benign_per_attack_case"], r)); m = RL["llm_cases_per_environment"]; at = [k for k in i if e.y[k]][: m // 2]; self.items[n] = at + [k for k in i if not e.y[k]][: m - len(at)]
    def cert(self, n):
        if n not in self.cr: self.cr[n] = real_certifiers(self.D, self.fold, n)
        return self.cr[n]


def llm_batch(model, tag, w, job):
    d, kind, *k = job; fb = d.endswith("with feedback"); f = I.AGENTS[d.split()[0]]
    if kind == "sim":
        A = [SimArena(w.b, i) for i in k[0]]; t = time.time(); res = f(model, A, BUD, w.cs.gate(sim_evidence)) if fb else f(model, A, BUD); s = (time.time() - t) / len(A); out = rows("simulated", d, tag, A, res, w.cs, "simulator", sim_evidence, {"unit": [int(w.b.campaign[i]) for i in k[0]], "seconds": [s] * len(A)})
    else:
        n, j = k; e = w.envs[n]; I_ = w.items[n][j:j + CFG["batch"]]; cl = [X8.cluster(e, i) for i in I_]; A = [RealArena(e, i, X7.CFG["windows_seconds"]) for i in I_]; C = w.cert(n); own = {i: C[("same environment", w.fold.get(c, 0))] for i, c in zip(I_, cl)}; gate = lambda a: own[a.i] is not None and own[a.i].gate(real_evidence)(a); t = time.time(); res = f(model, A, BUD, gate) if fb else f(model, A, BUD); s = (time.time() - t) / max(len(A), 1); out = []
        for a, r, i, c in zip(A, res, I_, cl):
            for src in ("other environments", "same environment"): z = C[(src, w.fold.get(c, 0))]; out += rows(n, d, tag, [a], [r], z, src, real_evidence, {"unit": [c], "seconds": [s]}) if z else []
    return {"rows": out, "text": [{"model": tag, "design": d, "arena": kind, "case": int(a.i), "y": a.y, "messages": r["messages"]} for a, r in zip(A, res)]}


def worker(tag, shard, of, stub, limit, resume, ck, device):
    st = Store(ck, f"exp17_{tag}", resume); todo = [j for j in llm_jobs()[shard::of] if not st.done(j)]; print(f"[{tag} worker {shard}] {len(todo)} batches to run", flush=True)
    if not todo: return
    w = World(); m = I.ScriptedModel() if stub else L.HFModel(CFG["models"][tag], device, CFG["max_new_tokens"]); t = time.time()
    for k, j in enumerate(todo, 1):
        if hours_left(limit) < .25: print(f"[{tag} worker {shard}] stopped on time, nothing lost", flush=True); sys.exit(3)
        st.save(j, llm_batch(m, tag, w, j))
        if k == 1 or k % 10 == 0: print(f"[{tag} worker {shard}] {k}/{len(todo)} batches, {time.time() - t:.0f} s, {hours_left(limit):.2f} h left", flush=True)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--rules", action="store_true"); p.add_argument("--llm", action="store_true"); p.add_argument("--stub", action="store_true"); p.add_argument("--models", nargs="+", default=list(CFG["models"])); p.add_argument("--limit-hours", type=float, default=11.0); p.add_argument("--resume-from"); p.add_argument("--workers", type=int, default=2); p.add_argument("--worker"); p.add_argument("--shard", type=int, default=0); p.add_argument("--of", type=int, default=1); p.add_argument("--device", default="cuda:0"); a = p.parse_args()
    base = pathlib.Path("/tmp/exp17_rehearsal") if a.stub else ROOT; ck = base / "checkpoints"; out = base / ("metrics" if a.stub else "results/metrics"); out.mkdir(parents=True, exist_ok=True); os.environ.setdefault("TA_START", str(time.time()))
    if a.worker: return worker(a.worker, a.shard, a.of, a.stub, a.limit_hours, a.resume_from, ck, a.device)
    if len(list(X7.DATA.glob("*.zip"))) < 7: subprocess.run([sys.executable, str(ROOT / "experiments/fetch_real_alerts.py")], check=True)
    if a.rules: J = [("s", k) for k in range(SM["rule_replicates"])] + [("r", n) for n in X8.ENVS]; pd.DataFrame([x for r in run_jobs(rule_job, J, Store(ck, "exp17_rules", a.resume_from), a.workers, a.limit_hours) for x in r]).to_csv(out / "exp17_rules.csv.gz", index=False)
    if a.llm:
        n = 2 if a.stub else X8.check_gpu(); late = False
        for tag in a.models:
            P = [subprocess.Popen([sys.executable, __file__, "--worker", tag, "--shard", str(i), "--of", str(n), "--device", f"cuda:{i}", "--limit-hours", str(a.limit_hours), *(["--stub"] if a.stub else []), *(["--resume-from", a.resume_from] if a.resume_from else [])]) for i in range(n)]; codes = [x.wait() for x in P]
            if any(c not in (0, 3) for c in codes): sys.exit(f"{tag}: a worker failed; finished batches are saved, so run the same command again")
            late |= 3 in codes
        if late: sys.exit(3)
        R = [Store(ck, f"exp17_{t}").load(j) for t in a.models for j in llm_jobs()]; pd.DataFrame([x for r in R for x in r["rows"]]).to_csv(out / "exp17_llm.csv.gz", index=False)
        with open(out / "exp17_transcripts.jsonl", "w") as f: [f.write(json.dumps(x) + "\n") for r in R for x in r["text"]]
    print("Experiment 17 written to", out)


def rule_job(j): return rules_sim(j[1]) if j[0] == "s" else rules_real(j[1])
if __name__ == "__main__": main()
