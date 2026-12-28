"""Audit of RCC and of AP-RDC against tests/audit_reference.py, which shares no code with the package."""
import itertools, math, pathlib, sys
import numpy as np, pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import audit_reference as A
from triage_assure import risk_model as R, simulator as S
from triage_assure.certify import AuditCertificate, Certificate, audits_needed, block_phi, certified_bounds, closable, compositions, crp_allowance, evidence_budget, exact_max, ledger
from triage_assure.robust import BlockSolver, robust_llr_set
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-x))


def world(r, sym=False):
    """Random parameters: kappa, theta = (theta_0(1), theta_1(1)), r[z][o] for M, B, E."""
    t0 = r.uniform(.02, .5); t1 = r.uniform(t0, 1 - t0) if sym else r.uniform(.02, .98); c = [list(r.dirichlet(np.ones(3))) for _ in range(2)]; return r.uniform(.05, 1), (t0, t1), c


def as_model(k, t, c, prior=.3):
    W = np.array([[[A.channel(k, t, c, o, z, y) for o in range(3)] + [1.] for z in (0, 1)] for y in (0, 1)]); return R.LatentClassModel(np.log(np.repeat(W[:, :, None], 3, 2)), np.log(np.array([[1 - t[y], t[y]] for y in (0, 1)])), lg(prior))


def test_component_likelihood_from_all_latent_configurations():
    r = np.random.default_rng(1)
    for _ in range(60):
        k, t, c = world(r); obs = list(r.integers(0, 3, r.integers(1, 5))); m = as_model(k, t, c)
        for y in (0, 1): assert math.isclose(A.block_likelihood(k, t, c, obs, y), A.block_closed_form(k, t, c, obs, y), rel_tol=1e-10)
        assert abs(A.phi(k, t, c, obs) - block_phi(m, np.bincount(obs, minlength=3))) < 1e-10


def test_rho_equals_kappa_squared():
    for k, th in itertools.product((0, .3, .8, 1.), (.2, .5, .9)):
        both = sum((th if s else 1 - th) * math.prod(k * s + (1 - k) * th for _ in (0, 1)) for s in (0, 1)); assert abs((both - th * th) / (th * (1 - th)) - k * k) < 1e-12


def test_dynamic_programme_equals_exhaustive_search():
    """Stage E1: difference below 1e-10, for the reference solver of RCC and for the new solver."""
    r = np.random.default_rng(2); worst = 0
    for _ in range(80):
        k, t, c = world(r); n = int(r.integers(2, 8)); obs = r.integers(0, 3, n); pairs = list(itertools.combinations(range(n), 2)); low = [p for p in pairs if r.random() < .12]; up = [p for p in pairs if r.random() < .3]; v, _ = A.worst_case(n, low, up, lambda b: A.phi(k, t, c, [obs[i] for i in b])); m = as_model(k, t, c); L = np.zeros((1, n, n), bool); U = L.copy()
        for a, b in low: L[0, a, b] = L[0, b, a] = True
        for a, b in up: U[0, a, b] = U[0, b, a] = True
        got = robust_llr_set([m], obs[None], L, U)[0, 0]; e = type("E", (), dict(o=obs[None], certain=L, upper=U)); new = Certificate([m]).bound(e)[0] - m.prior_logit; worst = max(worst, abs(got - v), abs(new - v))
    assert worst < 1e-10


def test_state_and_pair_counts():
    f = lambda k: np.zeros(len(k)); fine = [(1, 0, 0)] * 3 + [(0, 1, 0)] * 4; assert exact_max(fine, f)[1] == 4 * 5
    pairs = sum(all(a <= b for a, b in zip(t, s)) for s in itertools.product(range(4), range(5)) for t in itertools.product(range(4), range(5))); assert pairs == (4 * 5 // 2) * (5 * 6 // 2)      # product of (n+1)(n+2)/2, below the square of the number of states


def test_theorem1_lower_bound_and_its_failure_below_kappa_one():
    r = np.random.default_rng(3)
    for _ in range(300):
        _, t, c = world(r); lam = max(math.log((1 - t[0]) / (1 - t[1])), math.log(t[0] / t[1])); obs = list(r.integers(0, 3, r.integers(1, 9))); assert A.phi(1., t, c, obs) >= -lam - 1e-9
    c = [[.10 / .95, .55 / .95, .30 / .95], [.75 / .95, .05 / .95, .15 / .95]]; t = (.2, .8); add = lambda a, b: max(a, b) + math.log1p(math.exp(-abs(a - b)))
    ev = lambda k, n: (lambda f: f(1) - f(0))(lambda y: add(math.log(t[y]) + n * math.log(A.channel(k, t, c, 1, 1, y)), math.log(1 - t[y]) + n * math.log(A.channel(k, t, c, 1, 0, y)))); assert abs(ev(.9, 5) - A.phi(.9, t, c, [1] * 5)) < 1e-10
    need = {k: next((n for n in range(1, 20000) if lg(.3) + ev(k, n) <= lg(.04)), None) for k in (1., .999, .99, .9, .866)}; print(need)
    assert need[1.] is None and need[.999] > need[.99] > need[.9] > need[.866] > 2      # below kappa = 1, enough repeats about ONE activity do justify closure, but the number grows quickly as kappa approaches 1


def test_proposition3_boundaries_and_counterexample():
    r = np.random.default_rng(4)
    for _ in range(400):
        t0 = r.uniform(.01, .49); t1 = 1 - t0 if r.random() < .3 else r.uniform(t0, 1 - t0); k = 1. if r.random() < .3 else r.uniform(.01, 1); r0 = r.dirichlet(np.ones(3)); r1 = r0 * r.random(3); c = [list(r0), list(r1)]; a, b = (list(r.integers(0, 3, r.integers(1, 4))) for _ in range(2)); assert A.phi(k, (t0, t1), c, a + b) >= A.phi(k, (t0, t1), c, a) + A.phi(k, (t0, t1), c, b) - 1e-9
    broken = 0                                                                                      # outside theta_1 <= 1 - theta_0 the coarsest grouping can be too optimistic
    for _ in range(2000): t = (r.uniform(.3, .6), r.uniform(.8, .99)); c0 = r.uniform(.3, .9); c = [[1 - c0, c0, 0.], [1 - c0 * .2, c0 * .2, 0.]]; broken += A.phi(1., t, c, [1, 1]) < 2 * A.phi(1., t, c, [1]) - 1e-6
    assert broken > 0


# ---------------- closure theorem: exact probabilities over every history of an adaptive investigator
def exact_world(k, t, c, prior, tau, link, seen, depth, link1=None, bound=None, apart=0.):
    """Queries arrive one at a time. Each concerns the previous activity with probability `link` (hidden), else a new one. A link is
    revealed as certain with probability `seen`; otherwise it stays possible.
    A missing link is revealed as excluded with probability `apart`. The investigator closes at the first look that allows it. Returns P(closed), P(closed, attack)."""
    out = [0., 0.]; vis = lambda o, l: l and o != 2
    def bnd(obs, status):
        n = len(obs); low = [(i - 1, i) for i in range(1, n) if status[i] == 1]; up = [(i - 1, i) for i in range(1, n) if status[i] == 0]; v = A.worst_case(n, low, up, lambda b: A.phi(k, t, c, [obs[i] for i in b]) + (bound[1] if bound else 0))[0]; return lg(prior) + v + (bound[0] if bound else 0)
    def rec(obs, blocks, status, py):
        n = len(obs)
        if n and 1 in obs and bnd(obs, status) <= lg(tau):
            out[0] += sum(py); out[1] += py[1]; return
        if n == depth: return
        for same in ((False,) if n == 0 else (False, True)):
            for o in range(3):
                nb = blocks[:-1] + [blocks[-1] + [o]] if same else blocks + [[o]]; q = []
                for y in (0, 1):
                    l = (link1 if (y and link1 is not None) else link); pl = 1. if n == 0 else (l if same else 1 - l); old = A.block_closed_form(k, t, c, blocks[-1], y) if same else 1.; q.append(py[y] * pl * A.block_closed_form(k, t, c, nb[-1], y) / old)
                for st, ps in (((1, seen), (0, 1 - seen)) if vis(o, same) else ((2, apart), (0, 1 - apart)) if n and not same else ((0, 1.),)):
                    if ps > 0: rec(obs + [o], nb, status + [st], [x * ps for x in q])
    rec([], [], [], [1 - prior, prior]); return out


def test_theorem2_exactly_over_all_histories():
    r = np.random.default_rng(5); used = 0
    for _ in range(25):
        k = r.uniform(.3, 1); t = (r.uniform(.05, .3), r.uniform(.7, .95)); c = [[.1, .6, .3], [.75, .05, .2]]; tau = r.uniform(.04, .15); pc, pa = exact_world(k, t, c, .3, tau, r.uniform(.1, .9), r.uniform(0, 1), 4, apart=r.uniform(0, 1))
        if pc: used += 1; assert pa <= tau * pc + 1e-12
    assert used > 15


def test_threat_dependent_provenance_breaks_rcc_and_the_allowance_repairs_it():
    k, t, c = .9, (.2, .8), [[.1, .6, .3], [.75, .05, .2]]; tau = .06; w = dict(k=k, t=t, c=c, prior=.3, tau=tau, seen=.5, depth=4, apart=.7); share = lambda q: q[1] / q[0]
    clean = exact_world(link=.5, **w); diverse = exact_world(link=.95, link1=.2, **w); bursty = exact_world(link=.2, link1=.95, **w); print("attack share: no dependence %.4f, attacks more diverse %.4f, attacks more repetitive %.4f" % (share(clean), share(diverse), share(bursty)))
    assert share(clean) <= tau and share(diverse) > tau and share(bursty) < share(clean)                  # only MORE DIVERSE attack evidence is dangerous for closures that need several activities
    g = 3 * max(math.log(.8 / .05), math.log(.2 / .95)); q = exact_world(link=.95, link1=.2, bound=(g, 0.), **w); assert q[1] <= tau * q[0] + 1e-12      # gamma bounds the log-ratio of every grouping of four queries


# ---------------- the extension proposed in the review
def test_one_delta_per_block_is_not_enough():
    """With |log P_true / P_model| <= delta for both threat states, the block evidence can be wrong by 2 delta. One delta, as in the review, is refuted."""
    d = .2; model = {1: [.3, .7], 0: [.7, .3]}; true = {1: [.3 * math.exp(d), 1 - .3 * math.exp(d)], 0: [1 - .3 * math.exp(d), .3 * math.exp(d)]}; true[0][0] = .7 * math.exp(-d); true[0][1] = 1 - true[0][0]
    for y in (0, 1): assert all(abs(math.log(a / b)) <= d + 1e-12 or b == .7 and y == 1 or b == .3 and y == 0 for a, b in zip(true[y], model[y]))
    gain = math.log(true[1][0] / true[0][0]) - math.log(model[1][0] / model[0][0]); assert abs(gain - 2 * d) < 1e-9


def test_allowance_dominates_every_model_in_the_band():
    r = np.random.default_rng(6)
    for _ in range(200):
        k, t, c = world(r); d = r.uniform(0, .5); obs = [list(r.integers(0, 3, r.integers(1, 4))) for _ in range(3)]; true = sum(A.phi(k, t, c, o) + r.uniform(-d, d) - r.uniform(-d, d) for o in obs); m = as_model(k, t, c); assert true <= sum(float(block_phi(m, np.bincount(o, minlength=3))) for o in obs) + 2 * d * len(obs) + 1e-9


def test_pairwise_dependence_matrix_can_be_impossible():
    """kappa[EDR,EDR] = kappa[SIEM,SIEM] = 0 with kappa[EDR,SIEM] = 1 has no joint distribution: a1 = b and a2 = b force a1 = a2. One fidelity per source is always valid."""
    C = np.array([[1, 0, 1], [0, 1, 1], [1, 1, 1.]]); assert np.linalg.eigvalsh(C).min() < 0
    r = np.random.default_rng(7)
    for _ in range(100): s = r.random(6); M = np.outer(s, s); np.fill_diagonal(M, 1); assert np.linalg.eigvalsh(M).min() > -1e-12


def test_marginal_coverage_is_not_coverage_among_closures():
    """A set that fails for 5% of training samples can fail for 25% of closures, because failing samples close more. alpha / P(closed) is attained."""
    alpha, close = .05, .2; p_fail_close, p_ok_close = 1., (close - alpha) / (1 - alpha); assert abs(alpha * p_fail_close / (alpha * p_fail_close + (1 - alpha) * p_ok_close) - alpha / close) < 1e-12


def test_crp_allowance_equals_the_ratio_of_partition_probabilities():
    def crp(sizes, a): n = sum(sizes); return len(sizes) * math.log(a) + sum(math.lgamma(s) for s in sizes) - sum(math.log(a + j) for j in range(n))
    for sizes in ([1], [3, 2, 1], [5], [1] * 6): g, eta = crp_allowance(.5, 4., np.array([sum(sizes)])); assert abs(g[0] + eta * len(sizes) - (crp(sizes, .5) - crp(sizes, 4.))) < 1e-10


def test_reductions_and_monotonicity():
    m = R.oracle_model(S.SimConfig(rho=.75)); r = np.random.default_rng(8); o = r.integers(0, 4, (30, 7)); U = r.random((30, 7, 7)) < .3; U |= U.transpose(0, 2, 1); L = U & (r.random((30, 7, 7)) < .3); L &= L.transpose(0, 2, 1); e = type("E", (), dict(o=o, certain=L, upper=U)); b = Certificate([m]).bound(e); assert np.allclose(b, m.prior_logit + robust_llr_set([m], o, L, U)[0], atol=1e-10)      # no allowance: RCC
    m2 = R.oracle_model(S.SimConfig(rho=.5)); assert np.allclose(Certificate([m, m2]).bound(e), np.maximum(b, Certificate([m2]).bound(e)))                                      # finite set: RCC+
    assert (Certificate([m], delta=.1).bound(e) >= b - 1e-12).all(); e2 = type("E", (), dict(o=o, certain=np.zeros_like(L), upper=U | L)); assert (Certificate([m]).bound(e2) >= b - 1e-10).all()                # trusting fewer certain links never lowers the bound


def test_certified_bounds_enclose_the_exact_value():
    m = R.oracle_model(S.SimConfig(rho=.75)); f = lambda k: block_phi(m, k); r = np.random.default_rng(9)
    for _ in range(25): fine = [tuple(r.multinomial(r.integers(1, 4), (.3, .4, .3))) for _ in range(r.integers(2, 12))]; v, _ = exact_max(fine, f); lo, hi = certified_bounds(fine, f); assert lo <= v + 1e-9 and v <= hi + 1e-7


def test_budget_never_overspends_and_equals_threshold_rule_when_risks_are_low():
    r = np.random.default_rng(10)
    for _ in range(50): b = r.normal(-3, 1, 200); ok = r.random(200) < .8; d, q, _ = ledger(b, ok); assert np.all(np.cumsum(np.where(d, q - .04, 0)) <= 1e-9) and not (d & ~ok).any() and (not d.any() or q[d].max() <= .15); assert d[(1 / (1 + np.exp(-b)) <= .04) & ok].all()      # closes every alert that the per-alert rule closes


def test_budget_theorem_by_simulation():
    """Labels drawn from exactly the certified risks: the expected number of attacks closed is at most tau times the expected number closed."""
    r = np.random.default_rng(11); a = c = 0
    for _ in range(3000): b = r.normal(-3, 1, 60); y = r.random(60) < 1 / (1 + np.exp(-b)); d, _, _ = ledger(b, np.ones(60, bool)); a += y[d].sum(); c += d.sum()
    assert a / c <= .04 + 3 * math.sqrt(.04 * .96 / c)


def test_non_vacuity_condition():
    m = R.oracle_model(S.SimConfig(rho=.75)); lam = evidence_budget(m, 3); K = compositions(3); best = K[np.argmin(block_phi(m, K))]
    for d in (0, .3, .8, 1.5):
        for n in (1, 2, 4): v = m.prior_logit + n * (float(block_phi(m, best)) + 2 * d); assert (v <= lg(.04)) == closable(.3, .04, lam, n, d)


def test_audit_certificate():
    assert audits_needed(.04) == 74 and .96 ** 74 <= .05 < .96 ** 73; r = np.random.default_rng(12); rel = 0
    for _ in range(1500):
        c = AuditCertificate(.04)
        for x in r.random(400) < .045:
            if c.update(int(x)): rel += 1; break
    assert rel / 1500 <= .05 + 3 * math.sqrt(.05 * .95 / 1500)
    c = AuditCertificate(.04); k = next(i for i in range(1, 500) if c.update(0)); assert k >= 74


def test_general_block_functions_make_the_problem_np_hard():
    """Reduction from 3-PARTITION: with f(C) = 1 if the block has exactly S observations and 0 otherwise, m items of size about S/3 each reach the value m/3 iff they can be split into triples of sum S."""
    f = lambda S: (lambda k: (np.asarray(k).sum(-1) == S).astype(float)); block = lambda a: [(0, x, 0) for x in a]
    assert exact_max(block([26, 33, 41, 30, 35, 35, 28, 36, 36]), f(100))[0] == 3 and exact_max(block([27, 27, 27, 27, 43, 49]), f(100))[0] < 2


def test_decision_value_identity_and_sign():
    """The predictive probabilities of the next outcome average the next posterior back to the current one, and the value of a query is never negative, for a link of either kind."""
    r = np.random.default_rng(13); loss = lambda q: min(24 * q, 1 - q)
    for _ in range(200):
        k, t, c = world(r); c = [[x * .95 for x in v] for v in c]; pi = r.uniform(.05, .9); obs = list(r.integers(0, 3, r.integers(1, 4))); joint = [[], []]
        for y in (0, 1):
            for o in range(3): joint[y].append((pi if y else 1 - pi) * (A.block_closed_form(k, t, c, obs + [o], y) if _ % 2 else A.block_closed_form(k, t, c, obs, y) * A.block_closed_form(k, t, c, [o], y)))
            joint[y].append(.05 * (pi if y else 1 - pi) * A.block_closed_form(k, t, c, obs, y))                      # an error is uninformative
        j = np.array(joint); po = j.sum(0) / j.sum(); post = j[1] / j.sum(0); q = j[1].sum() / j.sum(); b = [(pi if y else 1 - pi) * A.block_closed_form(k, t, c, obs, y) for y in (0, 1)]; assert abs(po @ post - q) < 1e-12 and abs(q - b[1] / sum(b)) < 1e-10 and loss(q) - po @ np.array([loss(x) for x in post]) > -1e-12


def test_threat_allowance_when_attacks_are_more_diverse():
    """gamma + eta |H| equals or exceeds the true log-ratio of partition probabilities when some activities show only errors."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "experiments")); from run_experiment13b import allowance
    lp = lambda s, a: len(s) * math.log(a) + sum(math.lgamma(x) for x in s) - sum(math.log(a + j) for j in range(sum(s))); r = np.random.default_rng(14)
    for _ in range(100):
        n = int(r.integers(1, 9)); g = r.integers(0, 4, n); o = r.integers(0, 4, n); s = np.unique(g, return_counts=True)[1]; seen = len(set(g[o != 3])); gam, eta = allowance(4., .5, np.array([n]), np.array([(o == 3).sum()])); assert gam[0] + eta * seen >= lp(s, 4.) - lp(s, .5) - 1e-9
