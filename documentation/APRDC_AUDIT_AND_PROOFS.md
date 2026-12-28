---
title: "TriageAssure: Audit of RCC and Mathematical Development of AP-RDC"
---

# 1. Decision

- **RCC survives the audit.** All eight results are correct. Theorem 2 depended on an assumption that was stated only implicitly: the grouping of the evidence must not depend on the threat. A counterexample shows that this matters.
- **AP-RDC can be proved**, under explicit assumptions, as an extension that keeps the exact algorithm. Two claims in the attached review had to be corrected first (Section 3).
- **AP-RDC is safe but only modestly more useful.** In 24 simulated conditions the attack share stayed at or below 2.7% (limit 4%). It closed 1.16 times as many alerts as RCC, which misses the pre-declared target of 1.25. A much simpler rule closes as many.
- **Two parts do not work in practice.** An allowance large enough for a wrong evidence model closes almost nothing. On real alerts, a model from other environments closes nothing at all.
- **The risk budget is not a new idea.** It is the online false-discovery rule of Gang, Sun and Wang (2021), here applied to worst-case risks.
- **Language-model investigators have not been run.** Nothing here supports a claim about them.


# 2. Audit of the existing theory

Each result was re-derived from its assumptions. It was then checked numerically against a second implementation (`tests/audit_reference.py`) that is written in plain Python, enumerates every latent state and every partition, and imports nothing from the package. The checks are in `tests/test_audit.py`; all 22 pass.

| Result | Independent check | Verdict |
|---|---|---|
| Component likelihood, $\rho=\kappa^2$ | All latent states enumerated | Correct |
| Theorem 1 | 300 random settings, boundary $\kappa<1$ | Correct; wording tightened |
| Proposition 1 | Derivation | Correct |
| Theorem 2 | All histories of an adaptive investigator | Correct; **one assumption was only implicit** |
| Proposition 2 | Exhaustive search over partitions, error below $10^{-10}$ | Correct; "tractable" qualified |
| Proposition 3 | 400 random settings and a counterexample search | Correct |
| Theorem 3 | Derivation, exchangeability argument | Correct, but not a certificate |
| Decision value of a query | 200 random settings | Correct |


## 2.1 Component likelihood (Equations 4 to 6)

**Statement.** An observation follows the shared indication $z$ of its activity with probability $\kappa$ and its own marginal otherwise. Then $\varphi(C)$ is a log-ratio of two-term mixtures, and the correlation of two indications in one activity is $\rho=\kappa^2$.

**Derivation.** Let $F_i$ be 1 if query $i$ follows $z$ and let $z_i$ be the indication it reports. For $i\neq j$, $P(z_i=z_j=1\mid Y=y)=\sum_z\theta_y(z)[\kappa z+(1-\kappa)\theta]^2$ with $\theta=\theta_y(1)$. Subtracting $\theta^2$ leaves $\kappa^2\theta(1-\theta)$, and dividing by the variance gives $\kappa^2$. Conditioning on $z$ and summing out $F_i$ and $z_i$ separately for each $i$ gives the product form.

**Check.** Summation over all $2\cdot4^{n}$ latent configurations agrees with the closed form to a relative error below $10^{-10}$ in 60 random parameter settings.

**Boundary cases.** $\kappa=0$ gives naive Bayes. $\kappa=1$ makes repeats exact copies of the indication, but not of the outcome.

**Verdict.** Correct.

## 2.2 Theorem 1 (counts cannot be both useful and safe)

**Statement.** Let $\kappa=1$ and $\operatorname{logit}\pi-\lambda>\operatorname{logit}\tau$ with $\lambda=\max_z\log[\theta_0(z)/\theta_1(z)]$. A rule that uses only outcome counts and closes some count vector that can occur is unsafe for some investigator.

**Derivation.** For $\kappa=1$ both sums in $\varphi$ carry the same weights $L_z\ge0$. A ratio of sums with common non-negative weights is at least the smallest ratio of the coefficients, so $\varphi\ge-\lambda$ for every composition. The bound holds in 300 random settings.

**Gap found.** "That can occur" must read "that can occur within one activity". If the channel makes a mixed outcome impossible for a single activity (for example $r(M\mid0)=r(B\mid1)=0$), the constructed investigator never produces that count vector and the proof says nothing about it.

**Boundary case $\kappa<1$.** The theorem is specific to $\kappa=1$. With the simulation parameters, the number of benign answers about one activity that suffices for closure is:

| Fidelity $\kappa$ | 0.866 ($\rho=0.75$) | 0.90 | 0.99 | 0.999 | 1 |
|---|---|---|---|---|---|
| Benign repeats needed | 13 | 17 | 173 | 1,731 | impossible |

This is a limit of the model that should be stated: at $\rho=0.75$, thirteen repeats of one question are treated as enough.

**Verdict.** Correct after the wording is tightened. Corollary 1 (at least two activities in the example) is correct for $\kappa=1$ only.

## 2.3 Proposition 1 (sufficiency)

**Statement and derivation.** Given the grouping, the likelihood ratio depends on the evidence only through the multiset of compositions, so the factorisation theorem applies. This requires that the grouping itself carries no information about $Y$, the same assumption that is discussed under Theorem 2.

**Verdict.** Correct under that assumption.

## 2.4 Theorem 2 (closure guarantee)

**Statement.** If the evidence model and its parameters are correct and RCC closes only when $\bar q\le\tau$, then $P(Y=1\mid\text{closed})\le\tau+\epsilon$ for every adaptive investigator, where $\epsilon$ is the share of closures in which the bracket fails.

**Independent derivation.** For a history $h$ of queries, answers and metadata with true grouping $H_0$, the likelihood is a product of the investigator's choices, the grouping, the metadata and the answers. The first and third factors do not depend on $Y$ and cancel. The posterior at any stopping time is therefore the ordinary posterior, and summing over the closing histories gives the bound.

**Check.** For 25 random models, all histories of an adaptive investigator with up to four queries were enumerated, with visible, missing and excluded links and a stop at the first look that allows closure. The attack share among closures never exceeded $\tau$.

**Gap found.** The derivation needs $P(H_0\mid Y=1)=P(H_0\mid Y=0)$. The manuscript only implies this, through Equation (5). It is not a technicality. If the evidence about attacks is spread over more activities than the evidence about benign alerts (probability of a link 0.20 instead of 0.95), exact enumeration gives an attack share of **27.8%** for a rule with $\tau=6\%$. In the opposite direction (0.95 instead of 0.20) the share is 0.4%, so only attack evidence that is *more* diverse is dangerous. Without the difference it is 3.6%.

**Verdict.** Correct, but the assumption must be explicit. AP-RDC adds an allowance for it (Section 4.4).

## 2.5 Proposition 2 (exact computation)

**Statement.** The maximum separates over the components of $G_U$ and is found by dynamic programming over multisets in $O(\prod_t(n_t+1)^2)$ operations.

**Derivation.** Every partition has exactly one block that contains a given copy of the first remaining composition. Conditioning on that block gives the recursion. There are $\prod_t(n_t+1)$ states and exactly $\prod_t(n_t+1)(n_t+2)/2$ pairs of a state and a sub-multiset, so the stated order is right.

**Check.** In 80 random problems with two to seven observations, the RCC solver and the new solver both agree with exhaustive enumeration to better than $10^{-10}$.

**Gap found.** The text calls the maximum "tractable". It is polynomial if every lower component holds one observation (three compositions, $O(n^6)$), but not in general, because the number of distinct compositions can grow. For arbitrary block functions the problem is NP-hard (Section 4.6).

**Verdict.** Correct; the word "tractable" needs this qualification.

## 2.6 Proposition 3 (when the coarsest grouping is the worst case)

**Statement.** If $\theta_0(1)<\theta_1(1)\le1-\theta_0(1)$ and every observed outcome satisfies $r(o\mid1)\le r(o\mid0)$, merging blocks never lowers the evidence.

**Derivation.** The gain from merging is $\log g_1-\log g_0$ with $g_y=1+\theta(1-\theta)h(a_y)h(a'_y)$. The three monotonicity steps were re-derived and hold.

**Check.** 400 random settings, including $\kappa=1$, $\theta_1=1-\theta_0$ and near-zero parameters. Outside the condition on $\theta$, a random search finds violations, so the condition cannot simply be dropped.

**Boundary case.** Block likelihoods must be positive; otherwise both sides are $-\infty$ and the statement is empty.

**Verdict.** Correct.

## 2.7 Theorem 3 (uncertain parameters)

**Statement.** $P(Y=1\mid\text{closed})\le\tau+\epsilon_H+\epsilon_\psi$, where $\epsilon_\psi$ is the share of closures that RCC with the true parameters would not make.

**Verdict.** Correct, and it holds for any rule. It is a decomposition and not a certificate: $\epsilon_\psi$ cannot be observed. The statement that the maximum over 20 fits misses the true value for about 5% of fixed alerts was re-derived (the truth is the largest of 20 exchangeable values with probability 1/20). It is a statement for one alert. Section 4.3 shows why it does not transfer to closures.

## 2.8 Decision value of a query

**Statement.** Predictive probabilities average the next posterior back to the current one, and the value is non-negative by Jensen's inequality.

**Check.** 200 random settings, with and without a link, against the reference.

**Verdict.** Correct for the coherent posterior and the ungated loss, as the manuscript says.

## 2.9 Errors found in the manuscript

1. **Recalibration of two rules.** Section 7.1 and the caption of the methods table say that "all possible links" is Platt-scaled and that this explains part of its advantage over RCC. The code never scaled it, nor linkage averaging. The whole difference between that rule and RCC comes from alerts with conflicting evidence (Proposition 3). No number changes; the explanation was wrong.
2. **Theorem 1:** "that can occur" becomes "that can occur within one activity".
3. **Theorem 2:** independence of the grouping from the threat is now an explicit assumption, with the counterexample above.
4. **Proposition 2:** "tractable" is qualified.

The manuscript was changed only for these four points, including the matching sentence under its limitations.

# 3. Claims in the review that need correction

| Claim in the attached review or prompts | Finding |
|---|---|
| An allowance of $\sum_C\delta_C$ covers a block density error of $\delta_C$ | **Wrong by a factor of two.** The error enters numerator and denominator, so the allowance is $2\delta_C$. A two-outcome example attains it. The other prompt ($\delta_1+\delta_0$) is right |
| The additive bound $\tau+\epsilon_H+\epsilon_\theta$ follows from marginal coverage $1-\epsilon_\theta$ of the parameter set | **Wrong.** Coverage among closures can be as bad as $\epsilon_\theta/P(\text{closed})$: with 5% failures and a 20% closure rate, up to 25% of closures (Section 4.3) |
| Dependence can be given by a matrix $\kappa_{s,s'}$ over source pairs | **Not a valid model in general.** Two EDR answers that are independent of each other but both identical to one SIEM answer cannot exist. One fidelity $\kappa_s$ per source always gives a valid model, with $\rho_{ss'}=\kappa_s\kappa_{s'}$ |
| The density-ratio robustness term is new | Classical: Huber (1965), DeRobertis and Hartigan (1981), Wasserman (1992) |
| A detector of distribution shift can certify safe closure | **Impossible without labels.** The evidence distribution can stay the same while $P(Y\mid E)$ changes (Section 4.8) |
| "Attack Forecasting with Provenance Graphs, IEEE TDSC" | **Not found** in OpenAlex or by web search. Do not cite it without a DOI |

# 4. AP-RDC: definitions, theorems and proofs

## 4.1 The certificate

Let $E$ be the evidence and metadata of an alert, $H_0$ the true grouping, and $\mathcal{H}(E)$ the groupings between the lower and upper graph. Let $\Psi$ be a finite set of parameter vectors. AP-RDC computes

$$B(E)=\operatorname{logit}\pi_{\max}+\gamma+\max_{\psi\in\Psi}\ \max_{H\in\mathcal{H}(E)}\ \sum_{C\in H}\big[\varphi_\psi(C)+2\delta+\eta\big],\qquad r(E)=\sigma(B(E)). \qquad (1)$$

If the prior is estimated, $\operatorname{logit}\pi_{\max}$ is replaced by $\operatorname{logit}\pi_\psi$ inside the maximum. The allowances have the following meaning.

**A1 (bracket).** $H_0\in\mathcal{H}(E)$ on an event $\mathcal{G}$.

**A2 (block density).** Given $Y=y$ and $H_0$, blocks are independent with densities $p_y$, and some $\psi_0\in\Psi$ satisfies $|\log p_y(o_C)-\log p_{\psi_0,y}(o_C)|\le\delta$ for every block and both $y$.

**A3 (threat-dependent grouping).** $\log P(H_0\mid Y=1)-\log P(H_0\mid Y=0)\le\gamma+\eta|H_0|$.

**A4 (no other channel).** Given the history and the grouping, the choice of queries, the stopping rule and the metadata do not depend on $Y$, and $P(Y=1)\le\pi_{\max}$.

With $\delta=\gamma=\eta=0$ and one parameter vector, (1) is RCC. With several vectors it is RCC+. Both reductions are tested.

## 4.2 Theorem 4 (misspecification bound and closure)

**Theorem 4.** Under A1 to A4, on $\mathcal{G}$, $P(Y=1\mid E,H_0)\le r(E)$ at every stopping time. If alerts are closed only when $r(E)\le\tau$, then with $\epsilon_D=P(\mathcal{G}^c\mid D)$ and $D$ the event of closure,

$$P(Y=1\mid D)\le\tau(1-\epsilon_D)+\epsilon_D\le\tau+\epsilon_D. \qquad (2)$$

*Proof.* Consider a history $h$ that ends at the stopping time. By A4 its probability given $Y=y$ factorises into the terms for the queries and metadata, which are equal for both $y$, the term $P(H_0\mid Y=y)$, and $\prod_{C\in H_0}p_y(o_C)$. Hence

$$\operatorname{logit}P(Y=1\mid E,H_0)=\operatorname{logit}P(Y=1)+\log\frac{P(H_0\mid Y=1)}{P(H_0\mid Y=0)}+\sum_{C\in H_0}\log\frac{p_1(o_C)}{p_0(o_C)}.$$

By A3 the second term is at most $\gamma+\eta|H_0|$. By A2 each summand of the third is at most $\varphi_{\psi_0}(C)+2\delta$: the numerator is at most $e^{\delta}p_{\psi_0,1}$ and the denominator at least $e^{-\delta}p_{\psi_0,0}$. On $\mathcal{G}$ the grouping $H_0$ and the vector $\psi_0$ are among those maximised in (1), so the right side is at most $B(E)$. $D$ and $\mathcal{G}$ are functions of $(E,H_0)$, so integrating over $D\cap\mathcal{G}$ gives $P(Y=1,D\cap\mathcal{G})\le\tau P(D\cap\mathcal{G})$. Adding $P(D\cap\mathcal{G}^c)$ and dividing by $P(D)$ gives (2). ∎

**The factor 2 is needed.** Take a block with two outcomes, model probabilities $(0.3,0.7)$ under attack and $(0.7,0.3)$ otherwise, and move the first by $e^{\delta}$ up and $e^{-\delta}$ down. The evidence of that outcome moves by exactly $2\delta$.

## 4.3 Theorem 5 (learned parameters) and why marginal coverage fails

**Theorem 5.** Let $\Psi=\Psi(\mathcal{T})$ be computed from training data $\mathcal{T}$ that are independent of the new alert, and let $P[\Psi(\mathcal{T})\text{ satisfies A2}]\ge1-\alpha$. Then with probability at least $1-\alpha$ over $\mathcal{T}$, bound (2) holds conditionally on $\mathcal{T}$ for every investigator and every closure rule at level $\tau$. Averaged over $\mathcal{T}$,

$$P(Y=1,D)\le\tau P(D)+P(D\cap\mathcal{G}^c)+\alpha. \qquad (3)$$

*Proof.* On the event that $\Psi(\mathcal{T})$ satisfies A2, Theorem 4 applies conditionally on $\mathcal{T}$, because independence leaves the law of the new alert unchanged. The event does not depend on the investigator or on the rule, so the statement holds for all of them at once. For (3), bound the contribution of the other training sets by their probability $\alpha$. ∎

**Remark.** Dividing (3) by $P(D)$ gives $\alpha/P(D)$ and not $\alpha$. This is attained: if the 5% of training sets that fail lead to closure always and the others in 15.8% of cases, the total closure rate is 20% and 25% of all closures come from failed sets. A bound of the form $\tau+\epsilon_H+\alpha$, as proposed in the review, is therefore false.

**What is not proved.** A finite set of bootstrap refits has no guaranteed coverage. We measure it (Section 5.2). We also tried a set with a finite-sample guarantee, built by universal inference (Wasserman et al. 2020) and minimised over the unknown groupings. It is valid but useless here: in the pilot it still contained models with $\rho=0.05$ and $\rho=0.99$, so it would exclude almost nothing. This is reported as a negative result and not developed further.

## 4.4 Proposition 4 (groupings that depend on the threat)

**Proposition 4.** (i) If the ratio in A3 is unrestricted, no alert can be certified. (ii) If groupings follow Chinese restaurant processes with concentration $\alpha_1$ for attacks and $\alpha_0$ for benign alerts, then for $n$ queries

$$\log\frac{P(H\mid Y=1)}{P(H\mid Y=0)}=|H|\log\frac{\alpha_1}{\alpha_0}+\sum_{j=0}^{n-1}\log\frac{\alpha_0+j}{\alpha_1+j}, \qquad (4)$$

so A3 holds with equality for $\eta=\log(\alpha_1/\alpha_0)$ and $\gamma$ equal to the sum.

*Proof.* (i) For given evidence, let $P(H_0\mid Y=1)/P(H_0\mid Y=0)$ grow; the posterior tends to 1 and no fixed bound below 1 holds. (ii) The probability of a partition with block sizes $n_1,\dots,n_K$ is $\alpha^K\prod_k(n_k-1)!/\prod_{j<n}(\alpha+j)$. The factorials cancel in the ratio. ∎

The term is again a constant plus a sum over blocks, so it costs nothing in computation. For $\alpha_1\le\alpha_0$ the number of blocks in the recursion undercounts $|H|$ only on the safe side. For $\alpha_1>\alpha_0$ the implementation adds $\eta$ once for every error, because a block that holds only errors is not seen by the recursion.

## 4.5 Proposition 5 (when the certificate is vacuous)

Let $\lambda_{\max,n}=\max_C[-\varphi(C)]$ over blocks with at most $n$ observations be the largest benign evidence of one activity.

**Proposition 5.** An alert whose evidence concerns at most $K$ activities with at most $n$ observations each can be closed at level $\tau$ only if

$$K(\lambda_{\max,n}-2\delta-\eta)\ \ge\ \operatorname{logit}\pi_{\max}+\gamma-\operatorname{logit}\tau, \qquad (5)$$

and some such alert can be closed if (5) holds and links between activities can be excluded. If $\pi_{\max}>\tau$, $\gamma\ge0$ and $2\delta+\eta\ge\lambda_{\max,n}$, no alert can ever be closed.

*Proof.* The true grouping has at most $K$ blocks and each contributes at least $-\lambda_{\max,n}+2\delta+\eta$ to (1), and the maximum is at least this value. Equality is reached when every activity shows the most benign composition and $\mathcal{H}$ contains one grouping. The last sentence follows because the left side of (5) is then not positive. ∎

With the simulation parameters and $\rho=0.75$, $\lambda_{\max}$ is 1.10, 1.70, 1.93 and 2.48 for blocks of at most 1, 4, 7 and 14 observations, and the right side of (5) is 2.33. An allowance of $\delta=0.5$ would leave an activity that was asked once with 0.10 of its 1.10 units of evidence. Condition (5) is a design rule: it says how accurate the evidence model must be *before* a deployment is attempted.

## 4.6 Theorem 6 (exact computation, hardness, certified bounds)

**Theorem 6.** (i) The maximum in (1) separates over the components of $G_U$, and inside each the recursion of Proposition 2 is exact with $f(C)=\varphi_\psi(C)+2\delta+\eta$ in place of $\varphi$. (ii) For arbitrary block functions $f$ that depend on the composition only, the problem is strongly NP-hard. (iii) Let $\mathbf{n}$ be the multiplicities of the lower compositions. For any vector $\boldsymbol\lambda$ with $f(\mathbf{c})\le\boldsymbol\lambda\cdot\mathbf{c}$ for every block $\mathbf{c}\le\mathbf{n}$, the maximum is at most $\boldsymbol\lambda\cdot\mathbf{n}$. Splitting lower blocks into single observations can only raise the maximum.

*Proof.* (i) All allowances are sums over blocks. (ii) Given a 3-PARTITION instance with $3m$ integers $a_i$ between $S/4$ and $S/2$ and total $mS$, create a lower block with $a_i$ benign observations for each integer and set $f=1$ for blocks with exactly $S$ observations and 0 otherwise. The maximum is $m$ if and only if the instance has a solution, and 3-PARTITION is NP-hard even for numbers written in unary. (iii) Sum the inequality over the blocks of a partition. Every partition into unions of lower blocks is also a partition of the single observations. ∎

Part (ii) is about general $f$. We do not prove hardness for the specific $\varphi$ of the paper. The bound in (iii) is the dual of a configuration linear programme (Gilmore and Gomory 1961), solved by column generation with an exhaustive search over all blocks, so the reported value is a valid upper bound even if the iteration is stopped. A feasible partition gives a lower bound. The code always reports whether a value is exact or a bound, and uses the *upper* bound for decisions.

## 4.7 Theorem 7 (a risk budget over closures)

RCC demands $r(E)\le\tau$ for every closed alert. The target, however, is the share of attacks among *all* closures. AP-RDC therefore processes alerts in order and closes alert $i$ if

$$r_i\le c\quad\text{and}\quad\sum_{j\in\mathcal{R}_{i-1}}(r_j-\tau)+(r_i-\tau)\le0, \qquad (6)$$

where $\mathcal{R}_{i-1}$ are the earlier closures and $c=0.15$ caps the risk of any single one.

**This rule is not new.** It is the online false-discovery-rate rule of Gang, Sun and Wang (2021), which rejects while the running average of conditional local false discovery rates stays below a level, with a fixed barrier $c$; its batch form goes back to Sun and Cai (2007). What we add is that the risks may be *upper bounds* from (1) and that the grouping of the evidence is unknown.

**Theorem 7.** Let $\mathcal{E}$ contain the evidence of all alerts. If $P(Y_i=1\mid\mathcal{E})\le r_i$ for every closed alert, then for every time $n$, also a random one that depends on $\mathcal{E}$ only, the number $V_n$ of attacks among the closures $\mathcal{R}_n$ satisfies

$$E\left[\frac{V_n}{\max(1,|\mathcal{R}_n|)}\mid\mathcal{E}\right]\le\tau.$$

*Proof.* The set of closures is a function of $\mathcal{E}$. The conditional expectation of $V_n$ is $\sum_{j\in\mathcal{R}_n}P(Y_j=1\mid\mathcal{E})\le\sum_{j\in\mathcal{R}_n}r_j\le\tau|\mathcal{R}_n|$ by (6). ∎

**Assumption to watch.** The condition is on *all* evidence. It holds if alerts are independent given the parameters. Alerts of one campaign share a base rate, so the evidence of other alerts carries some information about $Y_i$. The simulations contain this dependence, and the experiment therefore tests the rule outside the exact scope of the theorem. If the bracket fails, the bound grows by the share of closures affected, as in (2).

Any alert that RCC+ closes, AP-RDC also closes, because a term $r_i-\tau\le0$ never violates (6). AP-RDC is therefore never less useful than RCC+.

## 4.8 Proposition 6 (what monitoring can and cannot certify)

**Proposition 6.** (i) No procedure that sees only unlabelled evidence can guarantee an attack share of at most $\tau$ under arbitrary shift. (ii) Suppose closures are released on the basis of $n$ audited proposals, that a release after some attacks implies a release after fewer, and that the probability of release is at most $\alpha$ whenever the attack share exceeds $\tau$. Then

$$n\ \ge\ \frac{\ln\alpha}{\ln(1-\tau)}, \qquad (7)$$

which is 74 for $\tau=4\%$ and 299 for $\tau=1\%$ at $\alpha=5\%$. (iii) Let $x_1,x_2,\dots$ be audited outcomes with $P(x_t=1\mid\text{past})\ge\tau$. For $b\in[0,1]$, the process $W_t=\prod_{s\le t}\left[1-b(x_s-\tau)/(1-\tau)\right]$ exceeds $1/\alpha$ at any time with probability at most $\alpha$, and so does an average of such processes.

*Proof.* (i) Two worlds with the same law of $E$ and with $P(Y=1\mid E)$ equal to 0 and 1 give the same data. (ii) A release must then include the outcome with no attack, which has probability $(1-p)^n$ for attack share $p$; let $p$ decrease to $\tau$. (iii) Each factor is non-negative and has conditional mean at most 1, so $W_t$ is a non-negative supermartingale and Ville's inequality applies. ∎

Part (iii) is standard (Waudby-Smith and Ramdas 2023), and a stronger version for selective decisions by language models exists (Khosravi and Huo 2026). With no attack found, our betting test needs 100 audits instead of the minimum of 74.


# 5. Controlled experiments

The configuration and five criteria were fixed and hashed before the run (`configs/experiment11_15.json`). Seeds are new. Closure requires $\tau=4\%$, and "upper limit" is the upper end of the 95% bootstrap interval over replicates. All results in Sections 5.1 to 5.5 are simulated.

| Criterion | Result |
|---|---|
| A1. AP-RDC is safe in all 24 conditions (upper limit at most 4%) | **Met** in 24 of 24. Worst estimate 2.7%, worst upper limit 3.2% |
| A2. AP-RDC closes more than RCC in all 24 conditions and at least 1.25 times as much on average | **Not met.** More in 20 of 24; 1.16 times on average (0.81 to 1.34) |
| A3. AP-RDC is safe with an investigator that keeps asking until it may close | **Met.** Worst upper limit 2.7% |
| A4. The rule with a sufficient allowance is safe | **Mostly untestable.** The two scenarios judged pass. In six of eight, no tested allowance covered the largest error |
| A5. The audit rarely releases an unsafe rule (at most 5%) | **Met.** 6 false releases in 840 |

## 5.1 Safety and usefulness of the risk budget (Experiment 11)

Two generators, two values of $\rho$ and six levels of redundancy, 60 replicates each.

| Rule | Safe conditions (of 24) | Worst attack share (%) | Worst upper limit (%) | Mean closure rate (%) |
|---|---|---|---|---|
| Outcome counts | 13 | 7.0 | 7.4 | 41.2 |
| All possible links | 24 | 2.8 | 3.4 | 22.8 |
| All possible links + budget | 19 | 4.4 | 4.8 | 37.5 |
| RCC | 24 | 2.8 | 3.5 | 19.2 |
| RCC+ | 24 | 2.1 | 2.7 | 13.8 |
| RCC + budget | 22 | 4.0 | 4.5 | 31.8 |
| **AP-RDC** (RCC+ and budget) | 24 | 2.7 | 3.2 | 23.0 |
| Oracle (true groups and parameters) | 24 | 2.6 | 3.0 | 30.1 |

The budget works as the theorem predicts: it raises the closure rate of RCC+ by a factor of 1.67 on average, and every estimate stays below 4%. Three points limit the result.

- AP-RDC closes *fewer* alerts than RCC in the four conditions with the highest redundancy.
- The simple rule that takes every possible link as real, without any budget, closes as many alerts as AP-RDC (22.8% against 23.0%) and is also safe in 24 conditions.
- The budget on top of the point estimate (RCC + budget) closes the most among the RCC variants, 31.8%, with every estimate at or below 4%, but its upper limit exceeds 4% in two conditions. It leaves no margin for estimation error.

## 5.2 Coverage of the parameter set (Experiment 11b)

Theorem 5 needs a set that dominates the true parameters for *all* alerts at once. The table shows how often this happened over 30 training samples per cell.

| Parameter set (ρ = 0.75; 60 / 120 / 480 training campaigns) | Training samples with all alerts dominated (%) | Closures dominated (%) | Closure rate with budget (%) |
|---|---|---|---|
| Point estimate (RCC) | 3 / 0 / 3 | 71.5 / 67.8 / 84.0 | 25.5 / 27.5 / 26.3 |
| Maximum of 20 refits (RCC+) | 57 / 53 / 30 | 97.5 / 99.1 / 99.1 | 16.1 / 19.2 / 21.5 |
| Decision-level band | 73 / 77 / 60 | 99.9 / 100.0 / 99.7 | 11.1 / 15.7 / 19.5 |
| Block-level band | 100 / 93 / 97 | 100.0 / 100.0 / 100.0 | 3.6 / 7.6 / 15.1 |

None of the practical sets reaches 95%, and more training data do not help the first three: a likely reason is that the intervals shrink around an estimate that is slightly off. The band over all blocks comes close but closes few alerts. The guarantee of Theorem 5 therefore does **not** apply to AP-RDC as run. Its safety in Section 5.1 is an empirical finding, supported by the high share of *closures* that are dominated.

## 5.3 Damaged provenance (Experiment 12)

| Damage (α = 0.5) | Bracket holds (%) | RCC: attacks / closed (%) | AP-RDC: attacks / closed (%) | All links + budget: attacks / closed (%) | AP-RDC, cautious bracket (%) |
|---|---|---|---|---|---|
| P0 clean | 99.9 | 1.8 / 11.5 | 2.1 / 12.2 | 3.4 / 23.5 | 1.9 / 5.2 |
| P1 ids missing | 99.8 | 1.8 / 9.7 | 2.1 / 10.0 | 3.4 / 23.5 | 1.9 / 5.2 |
| P2 ids wrong | 98.1 | 1.7 / 11.1 | 2.0 / 11.8 | 3.4 / 23.2 | 1.9 / 5.2 |
| P3 clock drift | 55.0 | 3.0 / 16.1 | 3.2 / 19.0 | 4.6 / 32.0 | 1.8 / 4.1 |
| P4 host errors | 99.9 | 1.8 / 11.5 | 2.1 / 12.2 | 3.4 / 23.5 | 1.9 / 5.2 |
| P5 cross-host activity | 99.9 | 1.8 / 11.5 | 2.1 / 12.2 | 3.4 / 23.5 | 1.9 / 5.2 |
| P6 delayed telemetry | 73.8 | 2.5 / 13.4 | 3.0 / 15.2 | 4.1 / 27.3 | 2.5 / 5.2 |
| P7 wide windows | 100.0 | 1.8 / 6.3 | 1.9 / 5.3 | 3.0 / 13.6 | 2.4 / 1.9 |
| P8 attacker splits repeats | 81.5 | 5.0 / 11.9 | 5.2 / 12.7 | 6.1 / 24.5 | 1.8 / 5.1 |
| P9 shared upstream id | 93.9 | 1.7 / 10.9 | 2.0 / 11.4 | 3.4 / 22.5 | 1.9 / 5.2 |

- Missing identifiers, wrong hosts and wide windows cost closures and not safety. This is expected, because the bracket ignores hosts and treats every missing identifier as an uncertain link.
- Clock drift breaks the bracket in most closures, yet AP-RDC stays below 4%. The all-links rule with a budget does not.
- **An attacker who can alter time stamps and identifiers defeats every method that uses the standard bracket.** At high redundancy the attack share is 5.0% for RCC and 5.2% for AP-RDC. A more cautious bracket, which ignores identifiers and links windows up to 40 minutes apart, brings it down to 1.8% but closes 5.1% instead of 12.7% of alerts.

## 5.4 Wrong evidence models and shift (Experiments 13 and 13b)

| Scenario: attacks among closures / closed (%) | RCC | AP-RDC | δ = 0.1 | δ = 0.2 | Specific allowance | Error δ, median and largest |
|---|---|---|---|---|---|---|
| S0 as trained | 1.9 / 15.6 | 2.2 / 18.7 | 1.4 / 8.9 | 0.8 / 2.0 | – | 0.01, 0.40 |
| S1 attacks look benign more often (channel) | 5.2 / 16.6 | 6.1 / 20.3 | 4.7 / 9.8 | 2.8 / 2.4 | – | 1.60, 2.04 |
| S2 stealthier attacks (theta 0.70) | 3.3 / 16.7 | 4.4 / 20.3 | 3.0 / 10.0 | 2.2 / 2.3 | – | 0.15, 0.77 |
| S3 stronger dependence (rho 0.95) | 2.2 / 16.8 | 2.4 / 20.5 | 1.6 / 10.0 | 1.2 / 2.4 | – | 0.04, 0.95 |
| S4 dependence differs by source | 1.3 / 15.0 | 1.8 / 18.0 | 0.8 / 8.2 | 0.2 / 1.7 | – | – |
| S5 prevalence 0.5 | 3.5 / 11.5 | 4.7 / 14.0 | 2.6 / 6.7 | 1.5 / 1.6 | 1.7 / 4.0 | 0.01, 0.42 |
| S6 redundant attacks, diverse benign | 1.0 / 21.6 | 2.1 / 28.6 | 1.4 / 14.8 | 0.7 / 4.6 | 0.6 / 30.3 | 0.01, 0.32 |
| S7 decoys (theta 0.56) | 8.3 / 17.0 | 9.7 / 20.5 | 7.2 / 9.7 | 5.8 / 2.4 | – | 0.36, 1.03 |

- **The model-error allowance is correct but not useful.** An allowance of 0.1 halves the closure rate, 0.2 leaves about 2%, and 0.3 leaves almost none. The errors in the shifted scenarios are larger than that. A certificate that covered them would close nothing.
- Without an allowance, AP-RDC exceeds 4% when attacks look benign more often (6.1%), are stealthier (4.4%), are more common (4.7%) or plant decoys (9.7%). RCC fails in the first and the last as well.
- Specific allowances work better. The one for the prior restored safety at a prevalence of 50%, but closed 4.0% of alerts instead of 14.0%. The one for the grouping raised closures and lowered risk when attacks are repetitive.
- When attack evidence is more diverse, the direction in which Theorem 2 can fail, no method exceeded 4% in the simulator (RCC 2.0%, AP-RDC 2.5%). The counterexample of Section 2.4 is therefore possible but was not reached here.
- The audit test released an unsafe rule in 6 of 840 runs. It is slow for safe rules as well: with about 150 proposed closures per run, it released AP-RDC in 6 of 40 runs without shift.

## 5.5 Scaling (Experiment 14)

| Observations | Lower components | Evidence | Solved exactly | Median time, exact (s) | Median time, bounds (s) | Largest gap (log-odds) |
|---|---|---|---|---|---|---|
| 10 | single observations | mixed | 3 of 3 | 0.002 | 0.052 | 0.00 |
| 10 | single observations | conflicting | 3 of 3 | 0.003 | 0.055 | 0.00 |
| 10 | blocks of 2 to 4 | mixed | 3 of 3 | 0.001 | 0.012 | 0.00 |
| 10 | blocks of 2 to 4 | conflicting | 3 of 3 | 0.001 | 0.034 | 0.00 |
| 50 | single observations | mixed | 3 of 3 | 0.413 | 0.268 | 0.00 |
| 50 | single observations | conflicting | 3 of 3 | 0.100 | 0.330 | 0.00 |
| 50 | blocks of 2 to 4 | mixed | 2 of 3 | 1.9 | 0.387 | 0.00 |
| 50 | blocks of 2 to 4 | conflicting | 3 of 3 | 1.3 | 0.244 | 0.00 |
| 100 | single observations | mixed | 0 of 3 | – | 0.650 | 0.00 |
| 100 | single observations | conflicting | 2 of 3 | 1.9 | 0.739 | 0.00 |
| 100 | blocks of 2 to 4 | mixed | 0 of 3 | – | 0.264 | 14.53 |
| 100 | blocks of 2 to 4 | conflicting | 0 of 3 | – | 1.0 | 4.32 |
| 250 | single observations | mixed | 0 of 3 | – | 3.1 | 0.00 |
| 250 | single observations | conflicting | 0 of 3 | – | 3.0 | 0.00 |
| 250 | blocks of 2 to 4 | mixed | 0 of 3 | – | 1.0 | 41.49 |
| 250 | blocks of 2 to 4 | conflicting | 0 of 3 | – | 0.776 | 8.91 |
| 500 | single observations | mixed | 0 of 3 | – | 5.3 | 0.00 |
| 500 | single observations | conflicting | 0 of 3 | – | 4.3 | 0.00 |
| 500 | blocks of 2 to 4 | mixed | 0 of 3 | – | 3.9 | 85.07 |
| 500 | blocks of 2 to 4 | conflicting | 0 of 3 | – | 2.7 | 17.24 |
| 1000 | single observations | mixed | 0 of 3 | – | 18.2 | 72.95 |
| 1000 | single observations | conflicting | 0 of 3 | – | 9.3 | 0.00 |
| 1000 | blocks of 2 to 4 | mixed | 0 of 3 | – | 21.3 | 166.09 |
| 1000 | blocks of 2 to 4 | conflicting | 0 of 3 | – | 9.3 | 29.78 |

An alert in the experiments has 4 to 14 observations, where the exact solver needs milliseconds. Exact solution is practical to about 50 observations. The certified bounds are tight up to 500 observations if every lower component is a single observation, and up to 1,000 if few results are malicious. They are **loose** when many blocks have been merged by certain links. In that case the code escalates, which is safe but useless. This is an open problem and not a solved one.

## 5.6 Real alerts (Experiment 15)

Four public environments, ten random splits by host and hour. The same alerts are reused between splits, so the counts are not independent. This is descriptive.

| Environment | Model error δ from other environments (median) | Largest allowance that permits any evidence (median) | Closed, other model (%) | Closed, own model (%) | Attacks among closures, own model |
|---|---|---|---|---|---|
| AIT-ADS | 1.17 | 0.09 | 0.0 | 1.3 | 0 of 45 |
| APT29 | 0.18 | 0.61 | 0.0 | 0.0 | 0 of 0 |
| DEDALE | 0.62 | 1.09 | 0.0 | 5.5 | 11 of 78 |
| SOCBED | 1.35 | 2.14 | 0.0 | 0.0 | 0 of 0 |

With a model from the other three environments, AP-RDC closes **nothing** in any environment. On AIT-ADS the estimated model error is far larger than the largest allowance that would leave any evidence. In the other three it would use up 29% to 63% of that allowance. With a model fitted in the same environment it closes 1.3% on AIT-ADS without an attack among 45 closures, and nothing on APT29 and SOCBED. On DEDALE 14% of its closures are attacks, far above 4%. On real data, AP-RDC is not an operational solution.

# 6. Novelty after a further search

| Component of AP-RDC | Closest work | Status |
|---|---|---|
| Worst case over groupings between certain and possible links, exact, as a closure rule | Zomlot et al. (2011); Denœux (2008); Bara (2026) | No equivalent found. This remains the main claim |
| Allowances inside the same recursion; condition for a vacuous certificate; counterexamples in Sections 2.4 and 4.3 | Density-ratio classes: Huber (1965), DeRobertis and Hartigan (1981) | The combination appears new. The density-ratio step is classical |
| Certified bounds for large alerts | Gilmore and Gomory (1961) | Known technique, new application |
| Risk budget over closures | Sun and Cai (2007); Gang, Sun and Wang (2021) | **Known rule**. New only with worst-case risks |
| Vacuity of risk certificates in security | Li (2026), arXiv 2608.12444; Kotte (2026), arXiv 2606.29054 | **Known concept.** Our condition concerns evidence per activity |
| Conformal or tested limits on automatic closure | Şahin and Mert (2026); Syed and Yasaei (2026), arXiv 2609.12365 | Known, for exchangeable or independent alerts |
| Sequential test for the error among automated decisions | Waudby-Smith and Ramdas (2023); Khosravi and Huo (2026), arXiv 2605.20270 | **Known.** Not to be claimed |
| Automatic closure by language-model agents | REFINE (2026), arXiv 2609.32516; SherAgent (2026), arXiv 2607.09176; RACE-SOC (2026) | Active field. REFINE states that it gives no formal guarantee. Only the abstracts of the other two were read |
| Provenance as a condition for agent actions | Koutidis et al. (2026), arXiv 2612.34533 | Restricts response actions, does not bound closure risk |

Several of these are preprints without peer review. One recent preprint on evidence dependence in multi-agent forensics (arXiv 2612.35142, 21 December 2026) could not be opened and must be read before submission. Two planned searches of OpenAlex could not run because its daily limit was used up; web searches replaced them.

# 7. Assessment

**What is strong enough to publish.** The exact worst case over groupings, the closure theorem with its assumption now explicit, the condition for the coarsest grouping, and the honest limits: marginal coverage does not protect closures, a density allowance uses up the evidence, and shift cannot be certified without labels.

**What a strict reviewer will attack.**

1. A one-line rule (all links real) closes as many alerts as AP-RDC in the simulations.
2. The parameter guarantee is empirical, not proved for the set that is used.
3. On real alerts the certificate transfers to no new environment.
4. No language-model investigator has been tested.

**Decision.** RCC stays the core of the paper. The risk budget should be added as an adaptation of a known rule, together with Theorem 5 and Propositions 4 to 6 as limits. The model-error allowance should be reported as a negative result. AP-RDC should **not** be presented as a certified autonomous framework, because the evidence does not support that.

# 8. What remains

| Priority in your plan | State |
|---|---|
| 1. Verify the RCC theorems | Done |
| 2. Simultaneous uncertainty sets | Done; practical sets do not reach 95% coverage |
| 3. Misspecification bound | Proved; not useful in practice |
| 4. AP-RDC closure guarantee | Proved under A1 to A4 |
| 5. Exact optimisation | Done; exact to about 50 observations, bounds beyond |
| 6. Controlled simulations | Done; A1, A3 and A5 met, A2 not met, A4 mostly untestable |
| 7. Language-model investigators | **Not run.** The pipeline exists and needs a GPU session on Kaggle |

The largest gap is the evidence model on real alerts. It needs labelled closures from the target environment. By Proposition 6, at least 74 audited closures without an attack are necessary before any release at 4%.

# References used in this report

1. P. J. Huber, "A robust version of the probability ratio test," *Ann. Math. Stat.*, 1965, doi: 10.1214/aoms/1177699803.
2. L. DeRobertis and J. A. Hartigan, "Bayesian inference using intervals of measures," *Ann. Stat.*, 1981, doi: 10.1214/aos/1176345391.
3. L. Wasserman, "Invariance properties of density ratio priors," *Ann. Stat.*, 1992, doi: 10.1214/aos/1176348912.
4. P. C. Gilmore and R. E. Gomory, "A linear programming approach to the cutting-stock problem," *Oper. Res.*, 1961, doi: 10.1287/opre.9.6.849.
5. W. Sun and T. T. Cai, "Oracle and adaptive compound decision rules for false discovery rate control," *J. Am. Stat. Assoc.*, 2007, doi: 10.1198/016214507000000545.
6. B. Gang, W. Sun, and W. Wang, "Structure-adaptive sequential testing for online false discovery rate control," *J. Am. Stat. Assoc.*, 2021, doi: 10.1080/01621459.2021.1955688.
7. L. Wasserman, A. Ramdas, and S. Balakrishnan, "Universal inference," *Proc. Natl. Acad. Sci. USA*, 2020, doi: 10.1073/pnas.1922664117.
8. I. Waudby-Smith and A. Ramdas, "Estimating means of bounded random variables by betting," *J. R. Stat. Soc. B*, 2023, doi: 10.1093/jrsssb/qkad009.
9. H. Khosravi and X. Huo, "Conformal selective acting: Anytime-valid risk control for RLVR-trained LLMs," NeurIPS 2026, arXiv 2605.20270.
10. Preprints without peer review: arXiv 2606.29054, 2607.09176, 2608.12444, 2609.01873, 2609.12365, 2609.32516; Şahin and Mert, doi: 10.20944/preprints202607.1357.v1. Workshop paper: arXiv 2612.34533. Journal article: RACE-SOC, doi: 10.32604/cmc.2026.088835.
11. Zomlot et al. (2011), Denœux (2008) and Bara (2026) are cited in full in the manuscript.
