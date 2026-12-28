import os, sys, json, pathlib
import numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "experiments"), str(ROOT / "tests")]
from triage_assure import aitads as A, simulator as S
from triage_assure.checkpoint import Store, run_jobs, TimeUp
from triage_assure.evidence import MAL, BEN, EMP
import ait_fixture

def test_alpha_controls_redundancy():
    f = lambda a: np.mean([len(set(r)) for r in S.simulate(S.SimConfig(alpha=a), 20, 20, np.random.default_rng(0)).latent["group"]]); assert f(.5) < 4 < 8 < f(8.0)
def test_log_time_formats():
    T = 1642723347
    for s in ["type=SYSCALL msg=audit(1642723347.123:45): x", '1.1.1.1 - - [21/Jan/2022:00:02:27 +0000] "GET /"', "[Fri Jan 21 00:02:27.123456 2022] [error]", "2022-01-21T00:02:27.308261+0000", "01/21/2022-00:02:27.308214", "Jan 21 00:02:27 host sshd", "1642723347.5 value"]: assert int(A.log_time(s)) == T, s
    assert A.log_time("no time here") is None

def tiny():
    t = np.array([0., 100, 130, 150, 700, 5000]) + 1e9; return {"t": t, "host": np.array([0, 0, 0, 1, 0, 0]), "det": np.zeros(6, int), "sig": np.array(["a", "b", "a", "b", "b", "a"], object)}
W = {"before": [-600, 0], "around": [-60, 60], "after": [0, 600]}
def test_case_outcomes_by_hand():
    c = A.build_cases(tiny(), np.array([1]), np.array([1]), {"b"}, {"a", "b"}, W); q = {k: c.outcome[0, i] for i, k in enumerate(A.QUERIES)}
    # index alert: host 0, t=100, itself suspicious, and never evidence in its own case
    assert q[0, 0, 0] == BEN and q[0, 0, 1] == BEN and q[0, 0, 2] == BEN and q[0, 1, 1] == MAL and q[0, 1, 2] == MAL and q[1, 0, 1] == EMP
def test_shared_records_by_hand():
    s = A.build_cases(tiny(), np.array([1]), np.array([1]), {"b"}, {"a", "b"}, W).shared[0]; i = {k: n for n, k in enumerate(A.QUERIES)}
    assert s[i[0, 0, 1], i[0, 1, 1]] and s[i[0, 0, 1], i[0, 0, 2]] and not s[i[0, 0, 0], i[0, 0, 2]] and not s[i[0, 0, 1], i[1, 0, 1]] and (s == s.T).all()
def test_unseen_signature_is_suspicious():
    c = A.build_cases(tiny(), np.array([1]), np.array([1]), set(), set(), W); assert c.outcome[0, 1] == MAL

def test_ait_pipeline_end_to_end_on_fake_data(tmp_path, monkeypatch):
    ait_fixture.write(tmp_path / "raw"); monkeypatch.setenv("TA_AIT_DIR", str(tmp_path / "raw")); monkeypatch.setenv("TA_CACHE", str(tmp_path))
    import run_experiment4_aitads as E; monkeypatch.setitem(E.CFG, "random_investigations_per_fold", 2); monkeypatch.setitem(E.CFG, "attack_cases_per_scenario", 80); monkeypatch.setitem(E.CFG, "benign_cases_per_scenario", 150)
    p = [E.parse(j) for j in E.parse_jobs()]; assert all(x["unusable"] == 0 and x["records"] == x["used"] for x in p)
    E.collect(p, [E.fold(j) for j in E.fold_jobs()], tmp_path); assert json.loads((tmp_path / "decision_exp4.json").read_text())["verdict"] in ("PURSUE", "LIMITED", "STOP")
def test_wrong_format_is_rejected(tmp_path):
    for k in ("wazuh", "aminer"): (tmp_path / f"fox_{k}.json").write_text('{"foo": 1}\n' * 10)
    with pytest.raises(ValueError): A.parse_scenario(tmp_path, "fox")
def test_missing_data_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError): A.parse_scenario(tmp_path, "fox")
def test_labels_csv_agrees_with_fallback(tmp_path):
    ait_fixture.write(tmp_path, 5, 1); a, s = A.load_phases(tmp_path / "labels.csv", ROOT / "configs/ait_attack_phases.json"); b, _ = A.load_phases(None, ROOT / "configs/ait_attack_phases.json"); assert s == "labels.csv" and a.keys() == b.keys() and a["fox"]["dirb"] == b["fox"]["dirb"]

def _sq(x): return x * x
def _boom(x):
    f = pathlib.Path(x[1]) / "crashed"
    if x[0] == 3 and not f.exists(): f.touch(); os._exit(137)      # what an out-of-memory kill looks like
    return x[0]
def test_checkpoint_resume_and_order(tmp_path):
    st = Store(tmp_path, "s"); st.save(2, 999); assert run_jobs(_sq, [1, 2, 3], st, 2, log=lambda *_: 0) == [1, 999, 9]
    assert run_jobs(_sq, [1, 2, 3], Store(tmp_path / "new", "s", resume_from=tmp_path), 1, log=lambda *_: 0) == [1, 999, 9]
def test_worker_killed_by_memory_is_retried(tmp_path):
    m = []; J = [(i, str(tmp_path)) for i in range(6)]; assert run_jobs(_boom, J, Store(tmp_path, "s"), 2, log=m.append) == list(range(6)) and any("retrying" in x for x in m)
def test_time_limit_saves_and_stops(tmp_path):
    with pytest.raises(TimeUp): run_jobs(_sq, list(range(50)), Store(tmp_path, "s"), 1, limit_h=1e-9, log=lambda *_: 0)
    assert 0 < len(list((tmp_path / "s").glob("*.pkl"))) < 50
