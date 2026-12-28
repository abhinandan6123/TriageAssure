"""Independent reference implementation for the audit. Written from the equations with plain Python loops; imports nothing from the package."""
import itertools, math


def channel(kappa, theta, r, o, z, y):
    """Equation (mix): P(o | z, y) = kappa r(o|z) + (1-kappa) sum_z' theta_y(z') r(o|z')."""
    return kappa * r[z][o] + (1 - kappa) * ((1 - theta[y]) * r[0][o] + theta[y] * r[1][o])


def block_likelihood(kappa, theta, r, obs, y):
    """Sum over every latent configuration: shared indication, and for each query whether it copies and its own indication."""
    tot = 0.0; pz = lambda z: theta[y] if z else 1 - theta[y]
    for z in (0, 1):
        for cfg in itertools.product((0, 1), (0, 1), repeat=len(obs)):
            p = pz(z)
            for i, o in enumerate(obs): copy, own = cfg[2 * i], cfg[2 * i + 1]; p *= (kappa if copy else 1 - kappa) * pz(own) * r[z if copy else own][o]
            tot += p
    return tot


def block_closed_form(kappa, theta, r, obs, y): return sum((theta[y] if z else 1 - theta[y]) * math.prod(channel(kappa, theta, r, o, z, y) for o in obs) for z in (0, 1))
def phi(kappa, theta, r, obs): return math.log(block_closed_form(kappa, theta, r, obs, 1)) - math.log(block_closed_form(kappa, theta, r, obs, 0))


def partitions(items):
    if not items: yield []; return
    a, rest = items[0], items[1:]
    for p in partitions(rest):
        yield [[a]] + p
        for i in range(len(p)): yield p[:i] + [[a] + p[i]] + p[i + 1:]


def components(n, edges):
    lab = list(range(n))
    for a, b in edges:
        x, y = lab[a], lab[b]
        if x != y: lab = [x if l == y else l for l in lab]
    return [[i for i in range(n) if lab[i] == c] for c in sorted(set(lab))]


def worst_case(n, lower_edges, upper_edges, value):
    """Exhaustive maximum of sum value(block) over all partitions between the two graphs."""
    low = components(n, lower_edges); up = components(n, list(lower_edges) + list(upper_edges)); where = {i: k for k, c in enumerate(up) for i in c}; best, count = -math.inf, 0
    for p in partitions(list(range(len(low)))):
        if any(len({where[low[j][0]] for j in b}) > 1 for b in p): continue
        count += 1; best = max(best, sum(value([i for j in b for i in low[j]]) for b in p))
    return best, count
