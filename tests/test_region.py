"""Continuous parameter region and certified optimiser. The reference values come from audit_reference.py, which shares no code with the package."""
import hashlib, itertools, json, math, pathlib, sys
import numpy as np, pytest
from scipy.optimize import minimize
import audit_reference as A
from triage_assure import region as G, risk_model as R, simulator as S
from triage_assure.baselines import Evidence, fit_component, fit_parameter_set
from triage_assure.certify import Certificate, compositions
from triage_assure.connected_components import component_labels
from triage_assure.robust import BlockSolver, bracket_holds, robust_llr, upper_blocks
ROOT = pathlib.Path(__file__).resolve().parents[1]; X0 = np.r_[.2, .8, math.sqrt(.75), .62, .15, .18, .23, .45, .27]


def small(rng, w=.03): c = np.r_[rng.uniform(.08, .35), rng.uniform(.6, .92), rng.uniform(.3, .9), X0[3:] * rng.uniform(.85, 1.15, 6)]; d = rng.uniform(0, w, 9); return c - d, c + d
def region_from(lo, hi, prior=-.8): return G.Region(np.atleast_2d(lo), np.atleast_2d(hi), prior)
def reference(x, blocks, prior):
    """Exhaustive maximum over all groupings at one parameter vector, plain Python."""
    t0, t1, k = x[:3]; m1, m0 = x[3:6], x[6:9]; D = m1 - m0; r1, r0 = m0 + (1 - t0) * D / (t1 - t0), m0 - t0 * D / (t1 - t0); items, low, up, n = [], [], [], 0
    for b in blocks:
        first = n
        for f in b:
            s = n
            for o, c in enumerate(f): items += [o] * c; n += c
            low += [(i, i + 1) for i in range(s, n - 1)]
        up += [(i, i + 1) for i in range(first, n - 1)]
    return prior + A.worst_case(n, low, up, lambda b: A.phi(k, (t0, t1), [list(r0), list(r1)], [items[i] for i in b]))[0]


def test_parameterisation_equals_the_component_model():
    m = R.oracle_model(S.SimConfig(rho=.75)); assert np.allclose(G.from_model(m), X0); K = compositions(8); from triage_assure.certify import block_phi; assert abs(G.block_evidence(X0[None], K)[:, 0] - block_phi(m, K)).max() < 1e-12


def test_box_bounds_and_gradient_intervals_contain_random_points():
    rng = np.random.default_rng(1); K = compositions(6)
    for t in range(80):
        lo, hi = small(rng, rng.choice([.002, .02, .06])); X = lo + (hi - lo) * rng.random((1500, 9)); X = np.vstack([X, np.where(rng.random((500, 9)) < .5, lo, hi)]); u, g = G.upper_and_lower(lo[None], hi[None], K); assert (u[:, :1] >= G.block_evidence(X, K)).all()
        j = t % 9; e = np.zeros(9); e[j] = 1e-6; d = (G.block_evidence(X[:300] + e, K) - G.block_evidence(X[:300] - e, K)) / 2e-6; assert (d >= g[0][:, 0, j][:, None] - 1e-3).all() and (d <= g[1][:, 0, j][:, None] + 1e-3).all()


def random_blocks(rng, n):
    out = [[] for _ in range(rng.integers(1, 4))]
    while n > 0: c = int(min(n, rng.integers(1, 4))); out[rng.integers(len(out))].append(tuple(int(v) for v in rng.multinomial(c, [.12, .55, .33]))); n -= c
    return [b for b in out if b]


def valid(x):
    """A real model: no negative entry in the channel P(o|z) or in P(o|z,y)."""
    t0, t1 = x[:2]; D = x[3:6] - x[6:9]; r = np.r_[x[6:9] + (1 - t0) * D / (t1 - t0), x[6:9] - t0 * D / (t1 - t0)]; return (r >= 0).all() and (G.channel(x[None])[0] >= G.FLOOR).all()


def test_certified_upper_bound_is_never_below_the_independent_maximum():
    """Exhaustive groupings times corners, random points and local optimisation in the region. Only real models count: a box may also hold
    parameter values with negative probabilities, for which the plain reference is meaningless."""
    rng = np.random.default_rng(2); used = 0
    for t in range(40):
        lo, hi = small(rng, .05); reg = region_from(lo, hi); B = random_blocks(rng, int(rng.integers(3, 7))); r = G.maximise(reg, B, eps=.02); P = [lo + (hi - lo) * rng.random(9) for _ in range(25)] + [np.where(rng.random(9) < .5, lo, hi) for _ in range(25)]; P = [x for x in P if valid(x)]
        if len(P) < 5: continue
        used += 1; v = [reference(x, B, -.8) for x in P]; s = P[int(np.argmax(v))]; f = lambda q: (lambda c: -reference(c, B, -.8) if valid(c) else 9.)(np.clip(q, lo, hi)); o = minimize(f, s, method="Nelder-Mead", options={"maxiter": 150}); best = max(max(v), -o.fun); assert r.status == "optimal" and r.upper >= best - 1e-9 and r.upper - r.lower <= .02 + 1e-9, (t, r, best)
    assert used >= 25


def test_union_of_boxes_and_pruning_keep_the_bound_valid():
    rng = np.random.default_rng(3); lo, hi = zip(*[small(rng, .02) for _ in range(40)]); reg = G.Region(np.array(lo), np.array(hi), -.8)
    for _ in range(15):
        B = random_blocks(rng, 8); r = G.maximise(reg, B, eps=.05); pt = reg.sample(rng, 4000); v = -.8 + sum(np.asarray(G.exact_max(tuple(sorted(f for f in b if sum(f))), lambda k: G.block_evidence(pt, k))[0]) for b in B if any(map(sum, b))); assert r.upper >= v.max(); q = G.maximise(reg, B, eps=1e-6, max_nodes=300); assert q.upper >= v.max()          # also when the search is stopped early
        z = G.maximise(reg, B, eps=.05, ceiling=r.lower - .5); assert z.status == "refused" and not np.isfinite(z.upper) or z.upper >= v.max()


def test_block_allowance_enters_the_maximum_exactly():
    rng = np.random.default_rng(4); x = X0; reg = region_from(x, x)
    for _ in range(10):
        B = random_blocks(rng, 5); items = [f for b in B for f in b if sum(f)]
        if not items: continue
        r = G.maximise(reg, B, eps=1e-6, add=.3); e = R.LatentClassModel; m = R.oracle_model(S.SimConfig(rho=.75)); from triage_assure.certify import block_phi, exact_max; v = -.8 + sum(exact_max(b, lambda k: block_phi(m, k) + .3)[0] for b in B if any(map(sum, b))); assert abs(r.upper - v) < 1e-6


def training(n=60, seed=5, **k): rng = np.random.default_rng(seed); b = S.simulate(S.SimConfig(rho=.75, alpha=8.), n, 20, rng); o = S.random_investigation(b, 4, 14, rng); return b, Evidence.from_batch(b, o), rng


def test_region_is_deterministic_and_covers_on_most_seeds():
    hit = 0
    for s in range(20):
        b, e, _ = training(60, s); f = lambda: G.fit_region(e.o, component_labels(e.certain, e.p), e.y, b.campaign, np.random.default_rng(s)); r = f(); q = f(); assert np.array_equal(r.lo, q.lo) and r.prior_logit == q.prior_logit; hit += r.contains(X0, math.log(.3 / .7))
    assert hit >= 16                                                    # a gross error would show; Experiment 18 measures coverage properly


def test_linked_pair_likelihood_is_unbiased_under_selection_by_identifiers():
    b, e, _ = training(1500, 9); s, *_ = G.linked_counts(e.o, component_labels(e.certain, e.p), e.y, b.campaign); q = s.sum(0)[:, :3]; q = q / q.sum(1, keepdims=True); p = np.exp(G._pair_table(X0[None])[0][:, :3]) * [1, 2, 1]; assert abs(q - p).max() < .012, (q, p)


def test_no_region_means_no_certificate():
    b, e, rng = training(60); none = np.zeros_like(e.certain); r = G.fit_region(e.o, component_labels(none, e.p), e.y, b.campaign, rng); assert r is None; c = G.ContinuousCertificate(r).bound(e); assert np.isinf(c).all() and set(G.decision(c, np.ones(len(c), bool), r)) == {G.MODEL_INVALID}
    q = region_from(X0, X0); q.info["fit_p"] = .001; assert set(G.decision(np.full(3, -9.), np.ones(3, bool), q)) == {G.MODEL_INVALID}; q.info["fit_p"] = .5; assert list(G.decision(np.array([-9., 0., np.inf]), np.array([True] * 3), q)) == [G.CERTIFIED_CLOSE, G.INVESTIGATE, G.INVESTIGATE] and G.decision(np.array([-9.]), np.array([False]), q)[0] == G.INVESTIGATE


@pytest.mark.parametrize("kappa", [1e-6, 1e-3, .999, 1.])
def test_boundary_dependence(kappa):
    x = X0.copy(); x[2] = kappa; reg = region_from(x, x, -.85)
    for B in ([[(0, 14, 0)]], [[(0, 1, 0)] * 14], [[(1, 0, 0), (0, 5, 0)]], [[(0, 1, 0)]]):
        r = G.maximise(reg, B); assert np.isfinite(r.upper) and r.upper >= r.lower - 1e-9
    if kappa <= 1e-6: one = G.block_evidence(x[None], [[0, 1, 0]])[0, 0]; assert abs(G.block_evidence(x[None], [[0, 14, 0]])[0, 0] - 14 * one) < 1e-3            # no dependence: evidence adds up


def test_empty_evidence_and_errors_leave_the_prior():
    reg = region_from(X0, X0, -.85); assert G.maximise(reg, []).upper == -.85 and G.maximise(reg, [[(0, 0, 0)]]).upper == -.85


def test_impossible_outcomes_do_not_break_the_bound():
    """A channel entry of zero: a benign result that a malicious-looking activity can never give."""
    x = X0.copy(); x[2] = 1.; x[4] = .45 * .25; lo, hi = x - .01, x + .01; hi[2] = 1.; reg = region_from(lo, hi); rng = np.random.default_rng(6)
    for B in ([[(0, 6, 0)]], [[(1, 0, 0), (0, 3, 0)]], [[(1, 1, 0)] * 3]): r = G.maximise(reg, B); pt = reg.sample(rng, 5000); v = -.8 + sum(np.asarray(G.exact_max(tuple(b), lambda k: G.block_evidence(pt, k))[0]) for b in B); assert np.isfinite(r.upper) and r.upper >= v.max()


def test_very_long_evidence_does_not_underflow():
    m = R.oracle_model(S.SimConfig(rho=.75)); k = np.array([[0, 3000, 0], [2000, 0, 0], [1000, 1000, 1000]]); v = BlockSolver(m).phi(k); assert np.isfinite(v).all() and np.allclose(v, G.block_evidence(X0[None], k)[:, 0]); assert all(0 <= p <= 1 for p in G.expit(v - 5))


def test_finite_set_equals_enumeration_over_groupings_and_parameters():
    """Checkpoint 3: the maximum over a finite parameter set and all groupings, against plain enumeration of the combined set."""
    b, e, rng = training(40); lab = component_labels(e.certain, e.p); base = fit_component(e.o, lab, e.y, e.tier); P = fit_parameter_set(e, b.campaign, base, rng, 4); T = S.simulate(S.SimConfig(rho=.75, alpha=2.), 3, 20, rng); E = Evidence.from_batch(T, S.random_investigation(T, 3, 7, rng)); B = Certificate(P).bound(E); done = 0
    for i, blocks in enumerate(upper_blocks(E.o, E.certain, E.upper)):
        v = []
        for m in P: x = G.from_model(m); v.append(reference(x, blocks, m.prior_logit) if any(sum(f) for z in blocks for f in z) else m.prior_logit)
        assert abs(max(v) - B[i]) < 1e-6; done += 1
    assert done == 60


def test_continuous_maximum_dominates_every_finite_set_inside_the_region():
    b, e, rng = training(120, 3); reg = G.fit_region(e.o, component_labels(e.certain, e.p), e.y, b.campaign, rng); pts = reg.sample(rng, 20); T = S.simulate(S.SimConfig(rho=.75, alpha=2.), 2, 20, rng); E = Evidence.from_batch(T, S.random_investigation(T, 4, 14, rng)); U = G.ContinuousCertificate(reg).bound(E)
    for i, B in enumerate(upper_blocks(E.o, E.certain, E.upper)): v = reg.prior_logit + sum(np.asarray(G.exact_max(tuple(sorted(f for f in z if sum(f))), lambda k: G.block_evidence(pts, k))[0]) for z in B if any(map(sum, z))); assert U[i] >= np.max(v) - 1e-9


def test_rcc_baseline_is_unchanged():
    """RCC is frozen: source hashes and stored outputs of the version delivered before the continuous region was added."""
    g = json.loads((ROOT / "tests/golden/rcc.json").read_text())
    for f, h in g["sha256"].items(): assert hashlib.sha256((ROOT / f).read_bytes()).hexdigest() == h, f
    m = R.oracle_model(S.SimConfig(rho=.75)); b = S.simulate(S.SimConfig(rho=.75, alpha=1.), 5, 20, np.random.default_rng(42)); e = Evidence.from_batch(b, S.random_investigation(b, 4, 14, np.random.default_rng(43))); assert np.allclose(m.prior_logit + robust_llr(m, e.o, e.certain, e.upper), g["bounds"], atol=1e-9)
