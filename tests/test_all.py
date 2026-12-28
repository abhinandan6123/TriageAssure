import json, pathlib, itertools
import numpy as np, pytest, networkx as nx
from scipy.special import expit
from triage_assure import simulator as S, risk_model as R, metrics as M
from triage_assure.evidence import Outcome, Observation, MAL, BEN, EMP, ERR
from triage_assure.provenance import adjacency, Metadata
from triage_assure.connected_components import component_labels, union_find_labels, features, FEATURE_SETS
from triage_assure.calibration import fit_platt, apply_platt, grouped_split
from triage_assure.decision import decide, optimal_loss, DISMISS, ESCALATE, CONTINUE, TAU_D, TAU_E, C_FN, C_FE
from triage_assure.decision_value import lookahead, dvi
from triage_assure.safety_gates import closure_gates, mandatory_escalation, audit_violations
from triage_assure.scheduler import RiskView, investigate, resolve, observations_at, SELECTION

rng = lambda s=0: np.random.default_rng(s)

@pytest.fixture(scope="module")
def world():
    cfg = S.SimConfig(rho=0.5, single_tier=False)
    b = S.simulate(cfg, 30, 20, rng(1)); return cfg, b

@pytest.fixture(scope="module")
def views(world):
    cfg, _ = world
    tr = S.simulate(cfg, 60, 20, rng(2)); obs = S.random_investigation(tr, 4, 14, rng(3)); p = obs >= 0
    adj = adjacency(tr.meta, "id_first", .25, id_known=p); lab = component_labels(adj, p)
    bl = R.fit_blind(obs, tr.y, tr.tier); cc = R.fit_component(obs, lab, tr.y, tr.tier)
    ones = np.where(p, np.arange(16)[None], -1)
    disc = R.fit_aggregate_discount(bl.llr(obs, ones, tr.tier), R.design_effect(adj, p), tr.y, bl.prior_logit)
    return {"blind": RiskView("blind", bl, "none"), "aggregate": RiskView("aggregate", bl, "id_first", discount=disc),
            "component": RiskView("component", cc, "id_first"), "oracle": RiskView("oracle", R.oracle_model(cfg), "true")}

def meta(host, centre, half, eid, source=None):
    a = lambda x: np.asarray([x]); return Metadata(a(host), a(centre).astype(float), a(half).astype(float), a(source or [0]*len(host)), a(eid))

# 1-3 evidence semantics
def test_four_distinct_outcomes(): assert len(Outcome) == 4 and Outcome.EMPTY != Outcome.BENIGN_CORROB
def test_empty_and_error_do_not_support_benign():
    for o in (Outcome.EMPTY, Outcome.ERROR): assert not Observation("edr", 0, o, "h", 0, 1).supports_benign
def test_empty_cannot_carry_event_id():
    with pytest.raises(ValueError): Observation("edr", 0, Outcome.EMPTY, "h", 0, 1, event_id="x")
def test_bad_window_rejected():
    with pytest.raises(ValueError): Observation("edr", 0, Outcome.EMPTY, "h", 1, 1)
def test_error_is_uninformative_in_simulator(): assert np.allclose(S.tier_channel()[..., ERR], .05)

# 4 graph
def test_users_worked_example():
    # Q1 host A 10:00-10:15, Q2 host A 10:10-10:20, Q3 host B 10:00-10:15
    a = adjacency(meta([0, 0, 1], [7.5, 15, 7.5], [7.5, 5, 7.5], [-1]*3), "entity_time", .2)[0]
    assert a[0, 1] and not a[0, 2] and not a[1, 2]
def test_same_host_disjoint_windows_not_linked():
    assert not adjacency(meta([0, 0], [10, 100], [5, 5], [-1, -1]), "id_first")[0].any()
def test_cross_host_same_event_linked():
    assert adjacency(meta([0, 3], [10, 100], [5, 5], [7, 7]), "id_first")[0, 0, 1]
def test_different_ids_veto_entity_time():
    m = meta([0, 0], [10, 10], [5, 5], [7, 8])
    assert not adjacency(m, "id_first")[0].any() and adjacency(m, "union")[0, 0, 1]
def test_same_source_alone_never_links():
    assert not adjacency(meta([0, 1], [10, 10], [5, 5], [-1, -1], [2, 2]), "id_first")[0].any()
def test_unreturned_ids_are_not_used(world):
    _, b = world; a = adjacency(b.meta, "id_only", id_known=np.zeros_like(b.outcome, bool)); assert not a.any()

# 5-7 components
def test_components_match_union_find_and_networkx():
    r = rng(5); a = r.random((200, 16, 16)) < .07; a = a | a.transpose(0, 2, 1); a[:, range(16), range(16)] = False
    p = r.random((200, 16)) < .7; lab = component_labels(a, p)
    for i in range(200):
        assert (lab[i] == union_find_labels(a[i], p[i])).all()
        g = nx.Graph(); g.add_nodes_from(np.flatnonzero(p[i])); g.add_edges_from((u, v) for u, v in zip(*np.nonzero(a[i])) if p[i, u] and p[i, v])
        assert nx.number_connected_components(g) == len(set(lab[i][p[i]]))
def test_component_features_by_hand():
    obs = np.array([[MAL, MAL, BEN, BEN, BEN, EMP]]); a = np.zeros((1, 6, 6), bool)
    for i, j in [(0, 1), (3, 4), (4, 5)]: a[0, i, j] = a[0, j, i] = True
    f = features(obs, a, component_labels(a, obs >= 0), np.zeros((1, 6), int))
    assert [int(f[k][0]) for k in ("n_B", "n_M", "m_B", "m_M", "c_empty")] == [2, 1, 2, 2, 1]
def test_conflicted_component_is_not_benign():
    obs = np.array([[MAL, BEN]]); a = np.array([[[False, True], [True, False]]])
    f = features(obs, a, component_labels(a, obs >= 0), np.zeros((1, 2), int)); assert f["n_B"][0] == 0 and f["n_M"][0] == 1
def test_empty_only_component_counts_for_nothing():
    obs = np.array([[EMP, ERR]]); a = np.zeros((1, 2, 2), bool)
    f = features(obs, a, component_labels(a, obs >= 0), np.zeros((1, 2), int)); assert f["n_B"][0] == f["n_M"][0] == f["m_B"][0] == 0
def test_duplicates_add_nothing_at_full_dependence():
    # rho=1 and a noiseless-given-z channel: a repeated record leaves the posterior unchanged
    W = np.full((2, 2, 1, 4), 1e-300); W[:, 0, 0, BEN] = W[:, 1, 0, MAL] = 1.0
    m = R.LatentClassModel(np.log(W), np.log(S.THETA), 0.0); t = np.zeros(3, int)
    one = m.llr(np.array([[MAL, -1, -1]]), np.array([[0, -1, -1]]), t); three = m.llr(np.array([[MAL]*3]), np.array([[0]*3]), t)
    indep = m.llr(np.array([[MAL]*3]), np.array([[0, 1, 2]]), t)
    assert np.isclose(one, three) and np.isclose(indep, 3 * one)

# simulator
def test_simulator_hits_target_correlation_and_fixed_marginals():
    for gen, rho in itertools.product(("copy", "copula"), (0, .25, .5, .75)):
        b = S.simulate(S.SimConfig(rho=rho, generator=gen), 1500, 20, rng(7)); z, g = b.latent["z"], b.latent["group"]
        same = g[:, :, None] == g[:, None]; same[:, range(16), range(16)] = False
        for y in (0, 1):
            zz = z[b.y == y] - S.THETA[y, 1]; assert abs(zz.mean()) < .015
            pr = zz[:, :, None] * zz[:, None]; s = same[b.y == y]; v = .16
            off = ~s; off[:, range(16), range(16)] = False
            assert abs(pr[s].mean() / v - rho) < .035, (gen, rho, y); assert abs(pr[off].mean() / v) < .02

# 8 Bayes
def brute(cfg, obs, group, tier):
    """Posterior by enumerating every shared latent and every per-query copy/own choice."""
    k = np.sqrt(cfg.rho); C = S.tier_channel(); L = []
    for y in (0, 1):
        tot = 1.0
        for g in set(group[obs >= 0]):
            mem = [i for i in np.flatnonzero(obs >= 0) if group[i] == g]; s = 0
            for zg in (0, 1):
                for ch in itertools.product((0, 1), repeat=len(mem)):
                    for own in itertools.product((0, 1), repeat=len(mem)):
                        p = S.THETA[y, zg]
                        for i, c, o in zip(mem, ch, own): p *= (k if c else 1 - k) * S.THETA[y, o] * C[tier[i], zg if c else o, obs[i]]
                        s += p
            tot *= s
        L.append(tot)
    return S.PRIOR * L[1] / (S.PRIOR * L[1] + (1 - S.PRIOR) * L[0])
def test_oracle_posterior_matches_brute_force(world):
    cfg, b = world; r = rng(8)
    for i in range(12):
        o = np.full(16, -1); s = r.choice(16, 6, replace=False); o[s] = b.outcome[i, s]
        lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"])[i:i+1], o[None] >= 0)
        assert np.isclose(expit(R.oracle_model(cfg).posterior_logit(o[None], lab, b.tier))[0], brute(cfg, o, b.latent["group"][i], b.tier))
def test_oracle_is_calibrated(world):
    cfg, _ = world; b = S.simulate(cfg, 1500, 20, rng(9)); o = S.random_investigation(b, 4, 14, rng(10))
    lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), o >= 0)
    assert M.ece(expit(R.oracle_model(cfg).posterior_logit(o, lab, b.tier)), b.y) < .012
def test_component_likelihood_reduces_to_naive_bayes_without_edges(views, world):
    _, b = world; o = S.random_investigation(b, 4, 10, rng(1)); ones = np.where(o >= 0, np.arange(16)[None], -1)
    m = R.oracle_model(S.SimConfig(rho=.5)); marg = np.einsum("yz,tzo->yto", S.THETA, S.tier_channel())
    nb = R.LatentClassModel(np.log(marg)[:, None], np.zeros((2, 1)), 0.0)
    assert np.allclose(m.llr(o, ones, b.tier), nb.llr(o, ones, b.tier))
def _look(v, b, o):
    adj, lab, s = v.state(b, o); link = adj if v.name in ("component", "oracle") else np.zeros_like(adj); return s, *lookahead(v.model, o, lab, b.tier, link)
def test_predictive_identity(views, world):
    _, b = world; o = S.random_investigation(b, 2, 9, rng(2))
    for k in ("blind", "component", "oracle"):
        s, base, post, pred = _look(views[k], b, o); open_ = o < 0
        assert np.allclose(pred.sum(-1), 1) and np.allclose((pred * expit(post)).sum(-1)[open_], expit(base)[open_])
def test_lookahead_equals_recomputation(views, world):
    # true graph: known in advance, so the lookahead must equal a full refit of the state
    _, b = world; v = views["oracle"]; o = S.random_investigation(b, 5, 9, rng(4)); _, base, post, pred = _look(v, b, o)
    for a in range(16):
        free = o[:, a] < 0
        for out in range(4):
            o2 = o.copy(); o2[free, a] = out; assert np.allclose(v.state(b, o2)[2][free], post[free, a, out])
def test_component_fit_recovers_dependence():
    cfg = S.SimConfig(rho=.5); b = S.simulate(cfg, 800, 20, rng(3)); o = S.random_investigation(b, 8, 16, rng(3))
    lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), o >= 0)
    m = R.fit_component(o, lab, b.y, b.tier); assert m.info["converged"]
    t = R.oracle_model(cfg); assert np.abs(m.llr(o, lab, b.tier) - t.llr(o, lab, b.tier)).mean() < .15

# 9 DVI
def test_dvi_nonnegative_when_uncalibrated(views, world):
    _, b = world; o = S.random_investigation(b, 2, 12, rng(6))
    for k in ("blind", "component", "oracle"):
        _, base, post, pred = _look(views[k], b, o); g, e = dvi(base, post, pred); assert g[o < 0].min() > -1e-9 and e[o < 0].min() > -1e-9
def test_loss_implies_tau_d(): assert np.isclose(C_FE / (C_FE + C_FN), TAU_D) and np.isclose(C_FN * TAU_D, C_FE * (1 - TAU_D))
def test_loss_concave():
    q = rng().random((2, 1000)); assert (optimal_loss(q.mean(0)) >= optimal_loss(q).mean(0) - 1e-12).all()

# 10-12 decisions and gates
def test_thresholds_are_the_frozen_ones(): assert (TAU_D, TAU_E) == (.04, .60)
def test_decision_boundaries():
    t, f = np.array([True]), np.array([False])
    assert decide([.04], t, f, f) == DISMISS and decide([.0401], t, f, f) == CONTINUE and decide([.6], t, f, f) == ESCALATE and decide([.5999], t, f, f) == CONTINUE
def test_failed_gate_blocks_dismissal(): f = np.array([False]); assert decide([0.], f, f, f) == CONTINUE
def test_budget_exhaustion_escalates(): f, t = np.array([False]), np.array([True]); assert decide([.2], t, f, t) == ESCALATE and decide([0.], f, f, t) == ESCALATE
def test_mandatory_overrides_low_risk(): t, f = np.array([True]), np.array([False]); assert decide([0.], t, t, f) == ESCALATE
def test_empty_search_can_never_close():
    o = np.full((1, 16), EMP); assert not closure_gates(o)[0] and decide([0.], closure_gates(o), mandatory_escalation(o), np.array([True])) == ESCALATE
def test_anchor_error_or_absence_blocks():
    o = np.full((2, 16), BEN); o[0, 0] = ERR; o[1, 1] = -1; assert not closure_gates(o).any()

@pytest.mark.parametrize("name", ["blind", "aggregate", "component", "oracle"])
@pytest.mark.parametrize("sel", SELECTION)
def test_engine_invariants(views, world, name, sel):
    _, b = world
    for B in (5.0, 13.0):
        tr = investigate(b, views[name], sel, B); out = resolve(tr); o = observations_at(b, tr, out["stop"])
        assert (out["cost"] <= B + 1e-9).all() and (tr.cost <= B + 1e-9).all()               # 13 budget
        assert (tr.order[:, 0] == 0).all() and (tr.order[:, 1] == 1).all()                    # shared anchors
        for row in tr.order: s = row[row >= 0]; assert len(s) == len(set(s))                  # 14 duplicates
        assert np.allclose((b.cost[None] * (o >= 0)).sum(1), out["cost"])
        assert not audit_violations(o, out["dismissed"]).any() and (out["n_ben"][out["dismissed"]] > 0).all()
        assert set(np.unique(out["decision"])) <= {DISMISS, ESCALATE}

def test_audit_detects_planted_violation():
    o = np.full((2, 16), EMP); o[1, :3] = BEN; assert audit_violations(o, np.array([True, True])).tolist() == [True, False]

# 15-18
def test_reproducible(world, views):
    cfg, b = world; b2 = S.simulate(cfg, 30, 20, rng(1)); assert (b.outcome == b2.outcome).all()
    a, c = (investigate(x, views["component"], "dvi", 7.5) for x in (b, b2)); assert (a.order == c.order).all() and np.array_equal(a.q, c.q)
def test_oracle_isolation(views, world):
    # scrambling every latent and the label must not move a deployable policy
    _, b = world; import copy; c = copy.deepcopy(b); c.y = 1 - c.y; c.latent = {"group": rng(9).permuted(b.latent["group"], axis=1), "z": 1 - b.latent["z"]}
    for k in ("blind", "aggregate", "component"): assert (investigate(b, views[k], "dvi", 7.5).order == investigate(c, views[k], "dvi", 7.5).order).all()
    a, d = (investigate(x, views["oracle"], "dvi", 7.5).order[:, :6] for x in (b, c)); assert (a != d).any()
def test_policy_cannot_see_unexecuted_outcomes(views, world):
    # changing outcomes of queries never executed leaves the path unchanged
    _, b = world; import copy; a = investigate(b, views["component"], "dvi", 7.5); ex = np.zeros_like(b.outcome, bool)
    for k in range(a.order.shape[1]): r = np.flatnonzero(a.order[:, k] >= 0); ex[r, a.order[r, k]] = True
    c = copy.deepcopy(b); c.outcome = np.where(ex, b.outcome, 3 - b.outcome); c.meta.event_id = np.where(ex, b.meta.event_id, 99)
    assert (investigate(c, views["component"], "dvi", 7.5).order == a.order).all()
def test_grouped_split():
    c = np.repeat(np.arange(50), 20); p = grouped_split(c, [.6, .2, .2], rng()); s = [set(c[i]) for i in p]
    assert not (s[0] & s[1] or s[0] & s[2] or s[1] & s[2]) and [len(x) for x in s] == [30, 10, 10]
def test_paths_shared_across_budget_prefix(views, world):
    _, b = world; a, c = investigate(b, views["blind"], "fixed", 5.), investigate(b, views["blind"], "fixed", 13.); assert (a.order[:, :3] == c.order[:, :3]).all()  # later steps may skip unaffordable queries
def test_budget_below_anchor_cost_rejected(views, world):
    with pytest.raises(ValueError): investigate(world[1], views["blind"], "dvi", 1.5)
def test_feature_sets_hold_no_latent_field():
    assert not {"y", "z", "group"} & set(sum(FEATURE_SETS.values(), ())) and set(FEATURE_SETS["M0"]) < set(FEATURE_SETS["M2"]) < set(FEATURE_SETS["M3"])

# statistics
def test_holm(): assert np.allclose(M.holm([.01, .04, .03]), [.03, .06, .06])
def test_platt_recovers_scale():
    r = rng(1); s = r.normal(0, 2, 40000); y = r.random(40000) < expit(.5 + .5 * s); a, b = fit_platt(s, y); assert abs(a - .5) < .05 and abs(b - .5) < .03
def test_sign_flip_and_mcnemar():
    assert M.sign_flip_p(np.ones(20)) < .001 and M.sign_flip_p(rng().normal(0, 1, 30)) > .01 and M.mcnemar_exact(np.array([True]*8), np.array([False]*8))["p"] == pytest.approx(2/256)
def test_configs_match_code():
    c = json.loads((pathlib.Path(__file__).resolve().parents[1] / "configs/experiment2.json").read_text()); assert (c["tau_D"], c["tau_E"]) == (TAU_D, TAU_E) and c["loss"]["false_dismissal"] == C_FN and c["budgets"] == [5., 7.5, 10., 13.]
