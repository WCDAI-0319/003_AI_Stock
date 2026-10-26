# Different mechanism: covariance-aware weights within the existing names

Status: fixed design before any covariance-policy performance. B016/B017 source
fallback negatives remain rejected; this proposal has no source-failure gate.

## Primary method and independent rationale

López de Prado's 23 May 2016 original HRP paper constructs correlation distances,
clusters their distance profiles with single linkage, orders leaves, and recursively
bisects that order by count. Each half's variance uses normalized inverse-diagonal
covariance weights; sibling allocations are proportional to inverse cluster
variance. It uses no matrix inverse. Source: original paper pages5-9 and AppendixA.3,
[original-paper mirror](https://smallake.kr/wp-content/uploads/2020/04/SSRN-id2708678.pdf),
[SSRN identity](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2708678).
SSRN returned403; mirror exposes the original31-page author document, not a secondary
explanation. This paper supports a different allocation mechanism, not our return,
9win,70x or2026 goal. Helper visually inspecting pages was unavailable; method text
and appendix code were cross-checked.

Root inference: current score weights choose names and assign their amounts without
explicitly modeling pairwise redundancy. Fixed names can still share substantial
common risk. Reallocating their same gross may change volatility drag and compound
wealth; it may also dilute profitable momentum, favor low-return/low-volatility
names or increase turnover. Those are material risks, not expected guaranteed gain.
Old concentration caps constrain one name/top3, not covariance structure. B009
subtracts market beta from scores BEFORE financial percentile/selection; this
proposal changes no score or membership. Repository code/model search found no HRP
or covariance allocation implementation; the only covariance occurrence was B009
market beta. This is not a renamed price/fallback/confirmation/mix variant.

## One fixed policy

Parent is normal historical60ce875748ded23e26ec4d2b,
confirmed_regime_first_quality_strong_recycle,160.32657409440688x9.
After its unchanged P3/probe/STRONG-recycle output, preserve0050 weight, preserve
every positive stock name and the total stock gross. Reallocate ONLY their relative
weights with original2016 HRP. Parent is called once/session and retains all state.
Original first-entryQ, Planner,35bps,15actualtickets,preopen/T+2 unchanged.

Use60 common arithmetic daily adjusted-price returns ending at j=t-1, matching the
existing short model's60-session horizon; no window search. A return needs both
adjacent originally observed positive closes and finite positive adjusted index.
Require every selected name's same60 rows to be complete and every variance positive.
No carried/imputed return for missing observations, no pairwise different samples,
no dropping names. Any missing/zero-variance/invalid covariance or zero-variance
cluster falls back to the ENTIRE original parent vector for that decision.
One name, empty basket, anchor and insufficient prefix also return parent.

Correlation distance is sqrt((1-rho)/2); single linkage acts on Euclidean distances
between its column profiles (not condensed direct correlation distances). Linkage
ties resolve by ascending cluster IDs: original code-order leaves, then merge-order
internal nodes. Each merge preserves ascending child IDs, matching the reference
linkage representation. Recursively bisect ordered leaves at floor(n/2). No optimal leaf
search, shrinkage, return forecast, linkage/window/mix grid or added exposure gate.
Singular covariance with positive cluster variances is allowed without inversion;
exact zero cluster variance is a whole-parent fallback, not an invented hedge.
NumPy-only small-basket implementation; no package install/payment/API.

## Bounded input diagnosis and prospective performance rule

First: zero-wallet historical input diagnosis, source/clock checks and causal unit
tests. Parent exogenous target composition may be reconstructed without engine or
Planner, reusing B018's exact output hash and risk fields as control; no portfolio
replay, no rebuilt native/long selection matrices or2026 reads. Verify covariance
samples, nonnegative/unlevered output, exact membership/gross/ETF preservation and
whether off-diagonal covariance actually changes weights relative to diagonal-only
inverse-variance allocation. No return scoring to decide dates/names.

Only if this mechanism is exercised with valid common samples and non-diagonal
weights: predeclare ONE new normal historical continuous1m OHLC account. Reuse parent
and benchmark accounts. Select only if all9annual wins,>=70x AND strictly higher
wealth than parent, with hard-rule accounting/clock checks. MDD only disclosed.
Otherwise reject with no own2026 and no revised window/linkage/blend. No forward
account is authorized by this document; any later exact selected-policy diagnostic
needs its own frozen historical identity/predeclaration under original general task.
No actual9/14or10/13 financial snapshot, no source-correction replay. Existing
multiple-forward and historical selection bias remain; no newOOS/Champion/LIVE claim.
