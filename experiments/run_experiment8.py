"""Experiment 8: language-model investigators on real alerts (needs a GPU and access to the model weights).

  python experiments/run_experiment8.py            all models, one process per GPU, resumable
  python experiments/run_experiment8.py --stub     rehearsal with a test double; writes outside results/
"""
import argparse, json, os, pathlib, subprocess, sys, time, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from triage_assure import real_alerts as A, llm_agent as L
from triage_assure.checkpoint import Store, hours_left
from triage_assure.evidence import BEN, MAL
import run_experiment7 as E7
CFG = json.loads((ROOT / "configs/experiment8.json").read_text()); C7 = E7.CFG; ENVS = list(C7["environments"]); FX, FR = CFG["fixed_evidence"], CFG["free_investigation"]; BENREP = 40
rng_of = lambda *k: np.random.default_rng(zlib.crc32(repr((CFG["seed"], *k)).encode()))


def load(): return {n: A.load_environment(E7.DATA, n, C7["environments"][n], C7) for n in ENVS}
def cluster(e, i): return f"{e.name}|{e.host[i]}|{int(e.t[i] // 3600)}"


def benign_repeat(case, qs, ans, rng):
    """A repeat that returns at least one event, all of them seen before, coded benign."""
    for _ in range(BENREP):
        r = A.repeat_query(case, qs, ans, C7["repeat_jitter"], rng)
        if r and r[1][1] and r[1][0] == BEN: return r
    return None


def fixed_items(envs):
    out = []
    for n, e in envs.items():
        rng = rng_of(n, "fixed"); idx = A.sample_cases(e, C7["benign_per_attack_case"], rng); cat = A.catalogue(e, C7["windows_seconds"]); k = 0
        for i in rng.permutation(idx):
            c = A.CaseQueries(e, i)
            for _ in range(60):
                q = [cat[j] for j in rng.permutation(len(cat))[:FX["base_queries"]]]; a = [c.ask(x) for x in q]; o = [x[0] for x in a]
                if MAL in o or BEN not in o or max(len(x[1]) for x in a) > CFG["records_shown"]: continue
                Q, R = list(q), list(a)
                while len(Q) < len(q) + max(FX["repeats"]):
                    r = benign_repeat(c, q, a, rng)                                  # always a repeat of a base question
                    if r is None: break
                    Q.append(r[0]); R.append(r[1])
                if len(Q) == len(q) + max(FX["repeats"]): out.append({"env": n, "case": int(i), "cluster": cluster(e, i), "y": int(e.y[i]), "q": Q, "a": R}); k += 1; break
            if k == FX["cases_per_environment"]: break
    return out


def free_items(envs):
    out = []
    for n, e in envs.items():
        rng = rng_of(n, "free"); idx = rng.permutation(A.sample_cases(e, C7["benign_per_attack_case"], rng)); m = FR["cases_per_environment"]; at = [i for i in idx if e.y[i]][: m // 2]; be = [i for i in idx if not e.y[i]][: m - len(at)]
        out += [{"env": n, "case": int(i), "cluster": cluster(e, i), "y": int(e.y[i])} for i in at + be]
    return out


def jobs(nf, nr):
    f = [(i, c, p) for i in range(nf) for p in FX["prompts"] for c in FX["conditions"]]; r = [(i, a) for a in FR["arms"] for i in range(nr)]; cut = lambda x, b: [tuple(x[k:k + b]) for k in range(0, len(x), b)]
    return [("fixed", b) for b in cut(f, FX["batch"])] + [("free", b) for a in FR["arms"] for b in cut([x for x in r if x[1] == a], FR["batch"])]


def fixed_transcript(envs, it, cond, prompt):
    e = envs[it["env"]]; t = L.Transcript(A.CaseQueries(e, it["case"]), prompt == "ledger", CFG["records_shown"]); b = FX["base_queries"]; n = b + (int(cond[6:]) if cond.startswith("repeat") else 0)
    for q, a in zip(it["q"][:n], it["a"][:n]): t.add(q, a)
    if cond.startswith("padding"): [t.pad(k, len(it["a"][b + k][1])) for k in range(int(cond[7:]))]
    return t


def run_batch(model, envs, FI, RI, job):
    kind, b = job; rows = []; iou, gap = C7["certain_link_iou"], C7["upper_gap_seconds"]
    if kind == "fixed":
        T = [fixed_transcript(envs, FI[i], c, p) for i, c, p in b]
        for (i, c, p), t, s in zip(b, T, model.generate([L.fixed_prompt(t) for t in T])):
            v = L.parse_verdict(s) or {"action": "invalid", "p": np.nan, "claims": np.nan}; rows.append({"item": i, "condition": c, "prompt": p, **{k: FI[i][k] for k in ("env", "case", "cluster", "y")}, **v, "distinct_benign": t.benign_activities(iou, gap), "reply": s})
        return rows
    T = [L.Transcript(A.CaseQueries(envs[RI[i]["env"]], RI[i]["case"]), a == "ledger", CFG["records_shown"]) for i, a in b]
    for (i, a), t, r in zip(b, T, L.investigate(model, T, FR["max_queries"], FR["max_invalid"])):
        seen, nov = set(), []
        for _, s in t.a: nov.append(None if not s else bool(s <= seen)); seen |= s
        rows.append({"item": i, "arm": a, **{k: RI[i][k] for k in ("env", "case", "cluster", "y")}, **r, "queries": len(t.q), "no_new": nov, "benign_answers": sum(x[0] == BEN for x in t.a), "malicious_answers": sum(x[0] == MAL for x in t.a), "distinct_benign": t.benign_activities(iou, gap)})
    return rows


def worker(tag, shard, n, stub, limit, resume, ck, device):
    envs = load(); FI, RI = fixed_items(envs), free_items(envs); J = jobs(len(FI), len(RI)); st = Store(ck, f"exp8_{tag}", resume); todo = [j for j in J[shard::n] if not st.done(j)]; print(f"[{tag} worker {shard}] {len(FI)} fixed and {len(RI)} free cases; {len(todo)} batches to run", flush=True)
    if not todo: return
    m = L.CountingStub() if stub else L.HFModel(CFG["models"][tag], device, CFG["max_new_tokens"]); t0 = time.time()
    for k, j in enumerate(todo, 1):
        if hours_left(limit) < .2: print(f"[{tag} worker {shard}] stopped on time, nothing lost", flush=True); sys.exit(3)
        st.save(j, run_batch(m, envs, FI, RI, j))
        if k == 1 or k % 10 == 0: print(f"[{tag} worker {shard}] {k}/{len(todo)} batches, {time.time() - t0:.0f} s, {hours_left(limit):.2f} h left", flush=True)


def reference(envs, FI):
    """M0, one vote per component and RCC on exactly the same evidence, fitted on the other three environments."""
    rows = []
    D = {n: E7.build(n, np.random.default_rng(zlib.crc32(repr((C7["seed"], n)).encode()))) for n in ENVS}
    for n in ENVS:
        rng = rng_of(n, "split"); pool = [x for k in ENVS if k != n for x in D[k]["fit"]]; att = {x[3] for x in pool if x[2]}; cal = set()
        for k in ENVS:
            for has in (True, False): g = sorted({x[3] for x in pool if x[3].startswith(k + "|") and (x[3] in att) == has}); cal |= set(rng.permutation(g)[: max(1, round(.3 * len(g))) if len(g) > 1 else 0])
        F, _ = E7.fit_all(E7.pack([x[:3] for x in pool if x[3] not in cal]), E7.pack([x[:3] for x in pool if x[3] in cal])); its = [(i, x) for i, x in enumerate(FI) if x["env"] == n]
        for r in [0, *FX["repeats"]]:
            e = E7.pack([(x["q"][: FX["base_queries"] + r], x["a"][: FX["base_queries"] + r], x["y"]) for _, x in its])
            for m in ("M0", "DEDUP", "RCC"): rows += [{"item": i, "method": m, "repeats": r, "cluster": x["cluster"], "p": 100 * p} for (i, x), p in zip(its, F[m](e))]
    return pd.DataFrame(rows)


def random_baseline(envs, RI):
    rows = []
    for i, it in enumerate(RI):
        e = envs[it["env"]]; c = A.CaseQueries(e, it["case"]); cat = A.catalogue(e, C7["windows_seconds"]); rng = rng_of(it["env"], it["case"], "random"); seen = set()
        for k, j in enumerate(rng.permutation(len(cat))[: FR["max_queries"]], 1):
            s = c.ask(cat[j])[1]
            if s: rows.append({"item": i, "k": k, "no_new": s <= seen}); seen |= s
    return pd.DataFrame(rows)


def collect(tags, ck, out):
    envs = load(); FI, RI = fixed_items(envs), free_items(envs); J = jobs(len(FI), len(RI)); fx, fr, st_ = [], [], []
    for t in tags:
        st = Store(ck, f"exp8_{t}")
        for j in J: (fx if j[0] == "fixed" else fr).extend({"model": t, **r} for r in st.load(j))
    out.mkdir(parents=True, exist_ok=True); pd.DataFrame(fx).to_csv(out / "exp8_fixed.csv.gz", index=False)
    for r in fr: st_ += [{"model": r["model"], "arm": r["arm"], "item": r["item"], "k": k, "no_new": v} for k, v in enumerate(r["no_new"], 1) if v is not None]
    pd.DataFrame(st_, columns=["model", "arm", "item", "k", "no_new"]).to_csv(out / "exp8_steps.csv", index=False)
    with open(out / "exp8_transcripts.jsonl", "w") as f: [f.write(json.dumps({k: r[k] for k in ("model", "arm", "env", "case", "transcript")}) + "\n") for r in fr]
    pd.DataFrame([{k: v for k, v in r.items() if k not in ("transcript", "no_new")} for r in fr]).to_csv(out / "exp8_free.csv", index=False)
    reference(envs, FI).to_csv(out / "exp8_reference.csv", index=False); random_baseline(envs, RI).to_csv(out / "exp8_random.csv", index=False)


def check_gpu():
    import torch
    if not torch.cuda.is_available(): sys.exit("Experiment 8 needs a GPU. On Kaggle choose the accelerator GPU T4 x2.")
    try: x = torch.ones(8, 8, device="cuda:0", dtype=torch.float16); (x @ x).sum().item()
    except Exception as e: sys.exit(f"This GPU does not work with the installed PyTorch ({e}). On Kaggle choose GPU T4 x2 instead of P100.")
    return torch.cuda.device_count()


def main():
    p = argparse.ArgumentParser(); p.add_argument("--stub", action="store_true"); p.add_argument("--models", nargs="+", default=list(CFG["models"])); p.add_argument("--limit-hours", type=float, default=11.0); p.add_argument("--resume-from"); p.add_argument("--worker"); p.add_argument("--shard", type=int, default=0); p.add_argument("--of", type=int, default=1); p.add_argument("--device", default="cuda:0"); a = p.parse_args()
    ck = pathlib.Path("/tmp/exp8_rehearsal/checkpoints") if a.stub else ROOT / "checkpoints"; out = pathlib.Path("/tmp/exp8_rehearsal/metrics") if a.stub else ROOT / "results/metrics"
    if a.worker: return worker(a.worker, a.shard, a.of, a.stub, a.limit_hours, a.resume_from, ck, a.device)
    if len(list(E7.DATA.glob("*.zip"))) < 7: subprocess.run([sys.executable, str(ROOT / "experiments/fetch_real_alerts.py")], check=True)
    n = 2 if a.stub else check_gpu(); os.environ.setdefault("TA_START", str(time.time())); late = False
    for tag in a.models:
        P = [subprocess.Popen([sys.executable, __file__, "--worker", tag, "--shard", str(i), "--of", str(n), "--device", f"cuda:{i}", "--limit-hours", str(a.limit_hours), *(["--stub"] if a.stub else []), *(["--resume-from", a.resume_from] if a.resume_from else [])]) for i in range(n)]; codes = [x.wait() for x in P]
        if any(c not in (0, 3) for c in codes): sys.exit(f"{tag}: a worker failed; finished batches are saved, so run the same command again")
        late |= 3 in codes
    if late: sys.exit(3)
    collect(a.models, ck, out); print("Experiment 8 collected in", out)


if __name__ == "__main__": main()
