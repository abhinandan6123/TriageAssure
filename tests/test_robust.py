import sys, pathlib, itertools, json
import numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "experiments"), str(ROOT / "src")]
from triage_assure import simulator as S, risk_model as R, real_alerts as A
from triage_assure.baselines import Evidence, one_per_component
from triage_assure.connected_components import component_labels
from triage_assure.evidence import MAL, BEN, EMP, ERR
from triage_assure.provenance import adjacency
from triage_assure.robust import BlockSolver, robust_llr, bracket_holds, minimum_components
model = R.oracle_model(S.SimConfig(rho=.5)); lo = lambda p: np.log(p / (1 - p))

def partitions(x):
    if not x: yield []; return
    for i in range(2 ** (len(x) - 1)):
        first = [x[0]] + [v for b, v in enumerate(x[1:]) if i >> b & 1]; rest = [v for b, v in enumerate(x[1:]) if not i >> b & 1]
        for p in partitions(rest): yield [first] + p

def test_solver_equals_exhaustive_search():
    r = np.random.default_rng(0); s = BlockSolver(model)
    for _ in range(60):
        f = [tuple(int(v) for v in r.multinomial(r.integers(1, 4), [.35, .45, .2])) for _ in range(r.integers(1, 7))]
        assert np.isclose(s.worst(f), max(sum(s.phi(np.sum(b, 0)) for b in p) for p in partitions(f)))

def _case(n=60, seed=3, **k):
    b = S.simulate(S.SimConfig(rho=.75, alpha=.5, **k), n, 20, np.random.default_rng(seed)); o = S.random_investigation(b, 4, 14, np.random.default_rng(seed)); return b, o, Evidence.from_batch(b, o)

def test_theorem2_robust_posterior_bounds_the_true_posterior_whenever_the_bracket_holds():
    b, o, e = _case(); m = R.oracle_model(S.SimConfig(rho=.75)); o2 = np.where(o == ERR, -1, o); g = b.latent["group"]
    ok = bracket_holds(e.certain, e.upper, g, e.p); t = m.llr(o2, component_labels(adjacency(b.meta, "true", true_group=g), o2 >= 0), b.tier); r = robust_llr(m, o, e.certain, e.upper)
    assert ok.mean() > .98 and (r[ok] >= t[ok] - 1e-9).all()

def test_theorem2_closure_guarantee_with_true_parameters():
    m = R.oracle_model(S.SimConfig(rho=.75)); b, o, e = _case(1200, 5); q = 1 / (1 + np.exp(-(m.prior_logit + robust_llr(m, o, e.certain, e.upper)))); d = q <= .04
    assert d.sum() > 500 and b.y[d].mean() <= .04

def test_error_outcomes_carry_no_information():
    assert np.allclose(S.tier_channel()[:, 0, ERR], S.tier_channel()[:, 1, ERR])

def test_theorem1_no_count_vector_is_safe_when_all_evidence_is_one_activity():
    m = R.oracle_model(S.SimConfig(rho=1.0)); s = BlockSolver(m); lam = np.log(.8 / .2); assert lo(.3) - lam > lo(.04)
    for k in itertools.product(range(8), repeat=3): assert lo(.3) + s.phi(k) > lo(.04) and s.phi(k) >= -lam - 1e-9

def test_minimum_components():
    assert minimum_components(.3, .04, np.log(4)) == 2 and minimum_components(.3, .5, np.log(4)) == 1

def test_equal_graphs_reduce_rcc_to_the_component_likelihood():
    b, o, e = _case(20); o2 = np.where(o == ERR, -1, o); assert np.allclose(robust_llr(model, o2, e.best, e.best), model.llr(o2, component_labels(e.best, o2 >= 0), b.tier))

def test_wider_bracket_is_never_less_cautious():
    b, o, e = _case(20); tight = robust_llr(model, o, e.certain, e.certain); assert (robust_llr(model, o, e.certain, e.upper) >= tight - 1e-9).all()

def test_one_vote_per_component():
    o = np.array([[MAL, BEN, BEN, EMP, ERR]]); a = np.zeros((1, 5, 5), bool)
    for i, j in ((0, 1), (2, 3)): a[0, i, j] = a[0, j, i] = True
    assert one_per_component(Evidence(o, np.array([0]), np.zeros((1, 5), int), np.zeros(5, int), a, a, a)).tolist() == [[1, 1, 0, 1]]

def _env():
    n = 5; return A.Environment("x", np.array([0., 50, 55, 70, 400]), np.zeros(n, int), np.array([0, 0, 1, 0, 0]), np.array([0, 1, 1, 0, 0]), np.array([0, 1, 1, 2, 3]), [{"h"}, {"h"}, {"h"}, {"g"}, {"h"}], np.array(["h"] * n, object), np.array(["r"] * n, object), ["d"])
def test_real_queries_by_hand():
    c = A.CaseQueries(_env(), 0); assert c.ask((0, 0, 0., 60.)) == (MAL, frozenset({1})) and c.ask((0, 1, 60., 100.)) == (BEN, frozenset({2})) and c.ask((0, 0, 60., 100.)) == (EMP, frozenset())
def test_alerts_on_the_index_event_are_never_returned(): assert A.CaseQueries(_env(), 1).ask((0, 0, 0., 10.))[1] == frozenset()
def test_repeats_return_nothing_new():
    c = A.CaseQueries(_env(), 0); q = [(0, 1, 0., 100.)]; a = [c.ask(q[0])]; r = np.random.default_rng(0)
    for _ in range(20): x = A.repeat_query(c, q, a, .2, r); assert x is not None and x[1][1] <= a[0][1]
def test_real_links():
    q = [(0, 1, 0., 100.), (0, 1, 5., 100.), (0, 1, 120., 200.), (0, 1, 900., 990.)]; a = [(BEN, frozenset({1})), (BEN, frozenset({1})), (BEN, frozenset({2})), (EMP, frozenset())]; _, C, U = A.graphs(q, a, .6, 60)
    assert C[0, 1] and not C[1, 2] and U[1, 2] and not U[2, 3]

def test_set_solver_equals_single_solver_and_exhaustive_search():
    from triage_assure.robust import SetSolver, robust_llr_set
    ms = [R.oracle_model(S.SimConfig(rho=r)) for r in (.3, .6, .9)]; T = SetSolver(ms); r = np.random.default_rng(5)
    for _ in range(40):
        f = [tuple(int(v) for v in r.multinomial(r.integers(1, 4), [.35, .45, .2])) for _ in range(r.integers(1, 7))]; assert np.allclose(T.worst(f), [BlockSolver(m).worst(f) for m in ms]); s = BlockSolver(ms[1]); assert np.isclose(T.worst(f)[1], max(sum(s.phi(np.sum(b, 0)) for b in p) for p in partitions(f)))
    b, o, e = _case(20); assert np.allclose(robust_llr_set(ms, o, e.certain, e.upper), [robust_llr(m, o, e.certain, e.upper) for m in ms])

def test_estimator_is_consistent_in_kappa():
    """The penalty must vanish with the sample size. With a fixed penalty per alert the estimate stays near 0.70 here."""
    b = S.simulate(S.SimConfig(rho=.75, alpha=2.), 1000, 20, np.random.default_rng(8)); o = S.random_investigation(b, 4, 14, np.random.default_rng(8)); lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), o >= 0)
    assert abs(R.fit_component(o, lab, b.y, b.tier).info["rho_hat"] - .75) < .04

def test_theorem3_parameter_set_containing_the_truth_is_safe():
    from triage_assure.baselines import doubly_robust_logit
    t = R.oracle_model(S.SimConfig(rho=.75)); wrong = R.oracle_model(S.SimConfig(rho=.1)); b, o, e = _case(1200, 5); f = lambda M: (doubly_robust_logit(M, e) <= lo(.04))
    both = f([wrong, t]); assert both.sum() > 300 and b.y[both].mean() <= .04 and not (both & ~f([t])).any() and b.y[f([wrong])].mean() > b.y[both].mean()

def test_linkage_averaging_equals_the_sum_over_all_partitions():
    from math import factorial; from triage_assure.robust import averaged_llr
    b, o, e = _case(3); al = 8.; L, U = component_labels(e.certain, e.p), component_labels(e.upper | e.certain, e.p); lw, lp = model.logW[:, :, 0], model.logPz; got = averaged_llr(model, o, e.certain, e.upper, al); like = lambda k, y: sum(np.exp(lp[y, z] + (np.array(k) * lw[y, z, :3]).sum()) for z in (0, 1)); seen = 0
    for i in range(len(o)):
        t = 0.
        for u in np.unique(U[i][e.p[i]]):
            f = [tuple(int(((L[i] == c) & (o[i] == x)).sum()) for x in range(3)) for c in np.unique(L[i][U[i] == u])]; f = [x for x in f if sum(x)]
            if len(f) > 7: t = None; break
            if f: P = list(partitions(f)); Z = [sum(np.prod([al * factorial(int(np.sum(B)) - 1) * like(np.sum(B, 0), y) for B in q]) for q in P) for y in (0, 1)]; t += np.log(Z[1] / Z[0])
        if t is not None: seen += 1; assert np.isclose(got[i], t)
    assert seen > 30

def test_proposition3_merging_benign_evidence_is_least_favourable():
    """kappa = 1 and theta_1 + theta_0 <= 1: joining benign-favouring blocks never lowers the risk. Outside the condition it can."""
    r = np.random.default_rng(1); g = lambda t, a, b: (1 - t + t * a * b) / ((1 - t + t * a) * (1 - t + t * b))
    for _ in range(3000): t0 = r.random() / 2; t1 = t0 + (1 - 2 * t0) * r.random(); a, b = r.random(2); assert g(t1, a, b) >= g(t0, a, b) - 1e-12
    assert g(.99, .3, .3) < g(.7, .3, .3)
    m = R.oracle_model(S.SimConfig(rho=1.)); s = BlockSolver(m)
    for _ in range(300): f = [(0, int(a), int(b)) for a, b in r.integers(0, 4, (r.integers(2, 6), 2)) if a + b]; assert not f or np.isclose(s.worst(f), s.phi(np.sum(f, 0)))

def test_coarsest_grouping_can_hide_a_malicious_finding():
    m = R.oracle_model(S.SimConfig(rho=.75)); s = BlockSolver(m); q = lambda v: 1 / (1 + np.exp(-(lo(.3) + v + s.phi((0, 2, 0))))); assert q(s.phi((1, 4, 0))) < .04 < q(s.worst([(1, 0, 0), (0, 4, 0)]))


def test_proposition3_holds_for_every_fidelity():
    """For any kappa: if no outcome favours attack and theta_0 < theta_1 <= 1 - theta_0, merging two blocks never lowers phi. Evaluated from equation (mix), not with the library."""
    r = np.random.default_rng(2)
    for _ in range(4000):
        t0 = r.random() / 2; t1 = t0 + (1 - 2 * t0) * r.random(); k = r.random() * .999 + .001; r0 = r.dirichlet(np.ones(4)); r1 = r0 * r.random(4); a, b = r.integers(0, 4, (2, 4)); P = {}      # r1 <= r0 for the four outcomes; the rest of its mass is an unseen fifth outcome
        for y, t in ((1, t1), (0, t0)): m = t * r1 + (1 - t) * r0; P[y] = lambda c, t=t, p=(k * r1 + (1 - k) * m), q=(k * r0 + (1 - k) * m): t * np.prod(p ** c) + (1 - t) * np.prod(q ** c)
        f = lambda c: np.log(P[1](c)) - np.log(P[0](c)); assert f(a + b) >= f(a) + f(b) - 1e-9
    m = R.oracle_model(S.SimConfig(rho=.5)); s = BlockSolver(m)
    for _ in range(300): f = [(0, int(a), int(b)) for a, b in r.integers(0, 4, (r.integers(2, 6), 2)) if a + b]; assert not f or np.isclose(s.worst(f), s.phi(np.sum(f, 0)))
