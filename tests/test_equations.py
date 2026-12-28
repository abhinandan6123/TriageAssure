"""Every numbered equation of the manuscript, written out naively from the text, must equal the library."""
import pathlib, sys
import numpy as np, pytest
from math import comb, exp, log
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "experiments"), str(ROOT / "src")]
from triage_assure import baselines as B, decision as D, decision_value as V, provenance as P, real_alerts as A, risk_model as R, simulator as S
from triage_assure.calibration import apply_platt, fit_platt
from triage_assure.connected_components import component_labels, composition, features
from triage_assure.evidence import BEN, EMP, ERR, MAL
from triage_assure.robust import robust_llr
lo = lambda p: log(p / (1 - p)); sg = lambda x: 1 / (1 + exp(-x))

@pytest.fixture(scope="module")
def d():
    r = np.random.default_rng(11); b = S.simulate(S.SimConfig(rho=.75, alpha=1.), 40, 20, r); o = S.random_investigation(b, 4, 12, r); return b, o, B.Evidence.from_batch(b, o)

def comps(lab, i): return [np.flatnonzero(lab[i] == c) for c in np.unique(lab[i][lab[i] >= 0])]

def test_edges_best_lower_upper(d):
    b, o, e = d; m = b.meta
    for a in range(60):
        I = np.flatnonzero(o[a] >= 0); W = {i: (m.centre[a, i] - m.half[a, i], m.centre[a, i] + m.half[a, i]) for i in I}
        for i in I:
            for j in I:
                if i == j: continue
                inter = min(W[i][1], W[j][1]) - max(W[i][0], W[j][0]); union = (W[i][1] - W[i][0]) + (W[j][1] - W[j][0]) - max(inter, 0); iou = max(inter, 0) / union; vis = m.event_id[a, i] >= 0 and m.event_id[a, j] >= 0; same = vis and m.event_id[a, i] == m.event_id[a, j]
                assert e.best[a, i, j] == (same if vis else m.host[a, i] == m.host[a, j] and iou >= .25); assert e.certain[a, i, j] == same; assert e.upper[a, i, j] == (same or inter > 0)

def test_real_edges():
    q = [(0, 0, 0., 100.), (0, 0, 0., 70.), (0, 1, 150., 200.), (1, 0, 165., 300.), (1, 0, 1000., 1100.)]; a = [(BEN, frozenset({1})), (EMP, frozenset()), (BEN, frozenset({2})), (BEN, frozenset({3})), (BEN, frozenset({1}))]; best, L, U = A.graphs(q, a, .6, 60)
    for i in range(5):
        for j in range(i):
            inter = min(q[i][3], q[j][3]) - max(q[i][2], q[j][2]); un = (q[i][3] - q[i][2]) + (q[j][3] - q[j][2]) - inter; l = bool(a[i][1] & a[j][1]) or (q[i][:2] == q[j][:2] and inter > 0 and inter / un >= .6); assert L[i, j] == best[i, j] == l and U[i, j] == (l or -inter <= 60)

def test_component_likelihood_and_posterior(d):
    b, o, e = d; c = S.SimConfig(rho=.75); m = R.oracle_model(c); k = np.sqrt(.75); r, th = S.CHANNEL, S.THETA; got = m.posterior_logit(o, e.lab, b.tier); po = lambda x, z, y: k * r[z, x] + (1 - k) * sum(th[y, v] * r[v, x] for v in (0, 1))
    for a in range(60): want = lo(.3) + sum(log(sum(th[1, z] * np.prod([po(o[a, i], z, 1) for i in C]) for z in (0, 1)) / sum(th[0, z] * np.prod([po(o[a, i], z, 0) for i in C]) for z in (0, 1))) for C in comps(e.lab, a)); assert np.isclose(got[a], want)

def test_component_features(d):
    b, o, e = d
    for a in range(200):
        K = [np.bincount(o[a, C], minlength=4) for C in comps(e.lab, a)]; assert e.f["n_M"][a] == sum(k[MAL] >= 1 for k in K) and e.f["n_B"][a] == sum(k[BEN] >= 1 and k[MAL] == 0 for k in K) and e.f["m_M"][a] == max(k[MAL] for k in K) and e.f["m_B"][a] == max([k[BEN] for k in K if k[MAL] == 0], default=0)
        n = (o[a] >= 0).sum(); E = np.triu(e.best[a][np.ix_(o[a] >= 0, o[a] >= 0)], 1).sum(); den = E / comb(n, 2); assert np.isclose(e.f["edge_density"][a], den) and np.isclose(e.f["edges_per_obs"][a], E / n) and np.isclose(e.f["n_eff_share"][a], 1 / (1 + (n - 1) * den)) and np.isclose(e.f["source_diversity"][a], len(set(b.meta.source[a][o[a] >= 0])) / n)

def test_estimation_objective(d):
    """The fitted parameters are a local minimum of the penalised negative log-likelihood written in the text."""
    b, o, e = d; m = R.fit_component(o, e.lab, b.y, b.tier); th = np.array(m.info["theta"]); kap = m.info["kappa"]; W = np.exp(m.logW[:, :, 0]); T = np.zeros((2, 4))
    for z in (0, 1): marg = [(1 - th[y]) * W[y, 0] + th[y] * W[y, 1] for y in (0, 1)]; T[z] = (W[0, z] - (1 - kap) * marg[0]) / kap            # inverts the mixture: channel r(o|z)
    assert np.allclose(T.sum(1), 1) and np.allclose((W[1, 1] - (1 - kap) * marg[1]) / kap, T[1])                                              # one channel serves both classes
    def J(th, kap, T):
        s = 0.
        for a in range(len(o)):
            y = b.y[a]; p = (1 - th[y], th[y])
            for C in comps(e.lab, a): s -= log(sum(p[z] * np.prod([kap * T[z, o[a, i]] + (1 - kap) * (p[0] * T[0, o[a, i]] + p[1] * T[1, o[a, i]]) for i in C]) for z in (0, 1)))
        t = np.r_[[lo(v) for v in th], lo(kap), np.log(T[:, :3] / T[:, 3:]).ravel(), 0., 0.]; return (s + R.RIDGE * (t ** 2).sum()) / len(o)
    j = J(th, kap, T)
    for dt, dk in ((np.array([.03, 0]), 0), (np.array([0, .03]), 0), (np.zeros(2), .03)): assert J(th + dt, kap + dk, T) > j and J(th - dt, kap - dk, T) > j
    assert np.isclose(m.prior_logit, lo(b.y.mean()))

def test_baseline_formulas(d):
    b, o, e = d; F, info = B.fit_all(e, e, min_pairs=1); q0 = F["M0"](e); ben = (o == BEN).any(1); y = b.y
    grid = np.unique(np.r_[0, q0]); ok = [t for t in grid if (1 + sum((q0 <= t) & ben & (y == 1))) / (len(y) + 1) <= .01]; assert info["crc_tau"] == (max(ok) if ok else -1)
    cnt = np.ones((2, 4)); [np.add.at(cnt[v], o[y == v][o[y == v] >= 0], 1) for v in (0, 1)]; p = cnt / cnt.sum(1, keepdims=True); L = np.array([sum(log(p[1, x] / p[0, x]) for x in w if x >= 0) for w in o]); n = (o >= 0).sum(1); dep = (n - 1) * e.f["edge_density"]; r = info["kish_r"]; pi = lo(y.mean()); s = pi + L / (1 + r * dep); pl = fit_platt(s, y); assert np.allclose(F["KISH"](e), apply_platt(pl, s))
    loss = lambda g: np.mean(np.log1p(np.exp(pi + L / (1 + g * dep))) - y * (pi + L / (1 + g * dep))); assert loss(r) <= min(loss(g) for g in np.linspace(0, 1, 101)) + 1e-12
    v = B.one_per_component(e)
    for a in range(100): top = [next(x for x in (MAL, BEN, EMP, ERR) if x in o[a, C]) for C in comps(e.lab, a)]; assert v[a].tolist() == [top.count(x) for x in range(4)]

def test_recalibrated_rcc_and_effective_threshold(d):
    b, o, e = d; F, _ = B.fit_all(e, e, min_pairs=1); m, pl, _ = B.fit_rcc(e, e, None, 0); s = m.prior_logit + robust_llr(m, o, e.certain, e.upper); assert np.allclose(F["RCC"](e), [sg(x) for x in s], atol=1e-9) and np.allclose(F["RCC-cal"](e), [sg(pl[0] + pl[1] * x) for x in s], atol=1e-9)
    tc = B.effective_threshold(pl, .04); q = apply_platt(pl, s); far = abs(q - .04) > 1e-9; assert ((q <= .04) == (1 / (1 + np.exp(-s)) <= tc))[far].all() and np.isclose(B.effective_threshold((0., 1.), .04), .04)

def test_decision_rule_and_dvi():
    assert np.isclose(D.C_FE / (D.C_FE + D.C_FN), D.TAU_D); x = np.linspace(0, 1, 101); assert np.allclose(D.optimal_loss(x), [min(24 * v, 1 - v) for v in x])
    r = np.random.default_rng(2); b = S.simulate(S.SimConfig(rho=.5, single_tier=False), 5, 20, r); o = S.random_investigation(b, 4, 8, r); m = R.oracle_model(S.SimConfig(rho=.5)); adj = P.adjacency(b.meta, "id_first", .25, id_known=o >= 0); lab = component_labels(adj, o >= 0); base, post, pred = V.lookahead(m, o, lab, b.tier, adj); g, _ = V.dvi(base, post, pred, (-.2, .9)); c = lambda s: sg(-.2 + .9 * s)
    for a in range(20):
        for j in np.flatnonzero(o[a] < 0)[:4]: assert np.isclose(g[a, j], D.optimal_loss(c(base[a, j])) - sum(pred[a, j, x] * D.optimal_loss(c(post[a, j, x])) for x in range(4)))
    assert np.allclose((pred * (1 / (1 + np.exp(-post)))).sum(-1), 1 / (1 + np.exp(-base)))

def test_simulator_parameters_in_the_text():
    assert S.THETA.tolist() == [[.8, .2], [.2, .8]] and S.CHANNEL.tolist() == [[.10, .55, .30, .05], [.75, .05, .15, .05]] and S.PRIOR == .3 and S.FIDELITY.tolist() == [1, .7, .4] and S.TIER_COST.tolist() == [2, 1, .5]
    for g in ("copy", "copula"):                                        # correlation of two latent indications in one activity, given Y
        b = S.simulate(S.SimConfig(rho=.5, generator=g, alpha=.05), 6000, 20, np.random.default_rng(1)); z, k = b.latent["z"], b.latent["group"]; s = (b.y == 1) & (k[:, 0] == k[:, 1]); assert abs(np.corrcoef(z[s, 0], z[s, 1])[0, 1] - .5) < .02

def test_platt_is_the_minimiser():
    from scipy.optimize import minimize
    r = np.random.default_rng(4); s = r.normal(-1, 2, 800); y = (r.random(800) < 1 / (1 + np.exp(.4 - .7 * s))).astype(int); f = lambda p: np.mean(np.log1p(np.exp(p[0] + p[1] * s)) - y * (p[0] + p[1] * s)); w = minimize(f, [0, 1], method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-14}).x; assert np.allclose(fit_platt(s, y), w, atol=1e-4)

def test_decision_cases_in_order():
    from itertools import product; from triage_assure.safety_gates import closure_gates, mandatory_escalation
    for a1, a2, x, q, last in product(range(4), range(4), range(4), (.01, .04, .3, .6, .9), (False, True)):
        o = np.array([[a1, a2, x]]); want = D.ESCALATE if (a1 == a2 == MAL) or q >= .6 else D.DISMISS if q <= .04 and ERR not in (a1, a2) and BEN in (a1, a2, x) else D.ESCALATE if last else D.CONTINUE
        assert D.decide(np.array([q]), closure_gates(o), mandatory_escalation(o), np.array([last]))[0] == want

def test_minimum_number_of_activities():
    from triage_assure.robust import minimum_components
    for pi in (.05, .3, .6):
        for tau in (.01, .04, .2):
            for lam in (.5, 1.4, 3.): k = minimum_components(pi, tau, lam); assert k >= (lo(pi) - lo(tau)) / lam - 1e-9 and (k == 1 or k - 1 < (lo(pi) - lo(tau)) / lam)

def test_least_favourable_grouping_from_the_definition():
    """Enumerates every partition between the graphs and evaluates each block with its own naive likelihood."""
    from test_robust import partitions
    r = np.random.default_rng(6); b = S.simulate(S.SimConfig(rho=.75, alpha=1.), 3, 20, r); o = S.random_investigation(b, 4, 7, r); e = B.Evidence.from_batch(b, o); m = R.oracle_model(S.SimConfig(rho=.75)); got = robust_llr(m, o, e.certain, e.upper); k = np.sqrt(.75); th, ch = S.THETA, S.CHANNEL; po = lambda x, z, y: k * ch[z, x] + (1 - k) * sum(th[y, v] * ch[v, x] for v in (0, 1))
    phi = lambda C: log(sum(th[1, z] * np.prod([po(x, z, 1) for x in C]) for z in (0, 1)) / sum(th[0, z] * np.prod([po(x, z, 0) for x in C]) for z in (0, 1)))
    lo_, up = component_labels(e.certain, e.p), component_labels(e.upper, e.p)
    for a in range(len(o)):
        t = 0.
        for U in comps(up, a): fine = [[int(o[a, i]) for i in np.flatnonzero(lo_[a] == c) if o[a, i] != ERR] for c in np.unique(lo_[a, U])]; fine = [f for f in fine if f]; t += max((sum(phi(sum(g, [])) for g in p) for p in partitions(fine)), default=0.) if fine else 0.
        assert np.isclose(got[a], t)

def test_restaurant_process():
    g = S.simulate(S.SimConfig(alpha=2.), 3000, 20, np.random.default_rng(3)).latent["group"]
    for j in (1, 3, 7): assert abs(np.mean(g[:, j] > g[:, :j].max(1)) - 2 / (j + 2)) < .01
