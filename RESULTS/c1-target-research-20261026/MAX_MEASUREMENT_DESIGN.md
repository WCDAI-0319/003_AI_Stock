# MAX measurement design, before any new strategy

## Approaches and root's choice

The resumed fixed INPUT authorizes autonomous method design and bounded research;
no repeated human design GO is needed. Root chooses a primary MAX-measurement
diagnosis, not a trading rule. Monthly lottery-demand/extreme-upside magnitude is
different from the rejected60day sign-count ID and the existing30percent/60row
absolute-shock guard. Alternative continuous volatility budgets overlap earlier
market/lowvol risk families and need a new calibration rationale; optimal no-trade
bands need an unverified forecast horizon/target-diffusion model. Those alternatives
are deferred, not declared universally disproven.

## Primary facts and external-validity limits

Bali,Cakici,Whitelaw(JFE2011) defines MAX as the greatest daily return in a calendar
month and sorts on the previous month's value for subsequent monthly returns.
Its USsample/equal- and value-weighted deciles do not establish TaiwanC1 goals.
The inspected paper does not specify an adequate-observation minimum, missing-day
policy or tie algorithm. Source: [author PDF,§2.1–2.2 andAppendix](https://pages.stern.nyu.edu/~rwhitela/papers/max%20jfe11.pdf).
Taiwan price limits can affect extreme-return ranking; the separate2018modified-MAX
formula has not been obtained. No such modifier or USprofit claim is adopted.

Source CODE/src/signals.py uses abs(adjusted-index dailyreturn)>.30 rolling60any.
Root verified actual local-mixture branch in prior source proof; the method helper
only reviewed the specified direct source. Existing eligible candidates already
exclude shock. This diagnosis asks whether MAX still varies meaningfully within
that shock-safe set and differs from the saved IDlabels, not whether a nonexistent
duplicate guard has been repaired.

## Explicit local measurement conventions

Use only fixed2017–2025 panel, adjusted-price index, observed-positive-close mask
and the same hashed trading calendar. No2026 price/result values, new data or
financial source correction. No original native/long generation or wallet replay.

Each signalclose j uses the most recent completed calendar trading month: current
month if the next KNOWN calendar session lies in a new month, otherwise previous
month. Only the future session DATE is used, as in the already-fixed T+2 calendar;
no next-session price. Thus first next-month preopen can use completed prior-month
observations. Prefix tests keep the same known full calendar while truncating prices.

A monthly return requires both adjacent scheduled sessions in the fixed price-date
axis, actual observed positive closes at both, and finite positive adjusted indices.
Require ALL calendar sessions' returns in the formation month. Missing sessions,
pre-month close or observations make that asset/month UNKNOWN; no fill/zero return.
Observed zero returns are valid; a month with only negative returns retains its
negative MAX. These strict-completeness choices are local conventions, not asserted
paper requirements. A month with no known sessions is UNKNOWN. Missing next-calendar
session is a clock error, not permission to guess a month boundary.

Reconstruct only the original price/momentum/MA/liquidity/coverage/shock eligible
set before financial percentile and the deterministic top500liquidity subset.
The original i1_i2 financial branch does not further restrict this price eligibility;
confirmed70/other branches are unsupported and fail closed. No old target generator.

For every fully known original eligible set, probe the original paper's upper-decile
boundary with NumPy linear90percentile. Values within1e-12of boundary are tied;
strictly above boundary excludes these ties. This is an observational diagnostic,
not an adopted trading filter. Never resolve ties by ticker order. Record unknown,
flat/variable set, upper count, ties crossing the10percentcount and correspondence
to cached FIPID>=0 exclusions only on jointly fully known sets. Compare within the
already shock-safe pool; trivial exclusion disjointness alone is not novelty proof.

Also record concentration in a descriptive10percent±0.1percentage-point band.
This band does NOT certify a legal limit-up event or modify MAX; no exchange-rule
claim or trading threshold is inferred. Report raw distribution/range, not a
fitted profitability threshold. No returns, annual performance or tickers are used
to choose measurement conventions.

## Scope and acceptance

Zero portfolio accounts/forward diagnostics/strategy targets. Need clock/source
checks and real comparative variation, not merely a different variable name.
If missingness or tied/capped values prevent defensible ranking, stop at that
measurement gap. If upper labels coincide with old filters on all jointly observed
sets, no new identifiable mechanism is established. Even passing measurement does
not approve a Taiwan trading rule: root must separately write and predeclare one
grounded policy, its historical selection criterion and account bound first.
No renewal of the consumed source exception, parameter sweep, Champion or LIVE.

## Implementation plan in the original TASK

Root is sole writer/calculator; use NumPy/pandas already installed, no services or
package changes. Create CODE/monthly_max_20261026.py for causal measurement and
eligible/probe primitives; tests/test_monthly_max_20261026.py for independent toy
clock/missingness/tie/source-support cases. Create tools/monthly_max_diagnosis_20261026.py
for one source-bound historical diagnosis/export under this same RESULTS and
ignored DATA/local. No engine/Planner/target-generator calls in diagnosis.

Interfaces: monthly_max_signal(dates,index,observed,calendar) returns per-signal
MAX,formation-month labels and per-month audit; price_eligibility(panel,features,
cfg,mixture) returns shock-safe and pre-shock masks; upper_decile_probe(values,
eligible) returns status/mask/cut/tie/variation metadata, UNKNOWN if any eligible
MAX is missing. Diagnostic cache must bind design/module/producer/parent/input
hashes before reuse; missing or mismatched proof fails closed.

- [ ] RED tests: month-end/current-month exclusion, negative/zero MAX, actual quote
  and calendar gaps, same-calendar price-prefix invariance, missing next session,
  capped ties/unknown probe and agreement with frozen original source on a toy.
- [ ] Minimal GREEN implementation, then targeted tests only.
- [ ] Predeclare B029 zero-wallet bound/producers; root computes once and saves
  month/day aggregate diagnosis, source hashes, native-call review and limitations.
- [ ] Interpret measurement without return scoring; record a specific next step.
  Saved34wallets/55prior tests remain exact reusable evidence, no replay.
