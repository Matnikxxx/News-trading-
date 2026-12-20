# Model changelog

## Versions

_no rows_

## Hypotheses tested (ablation, paired bootstrap on walk-forward log loss, holdout excluded)

| hypothesis | delta_logloss | ci_low | ci_high | n | verdict | status |
|---|---|---|---|---|---|---|
| drop price_action from logreg | 0.01916 | 0.0072 | 0.03138 | 2479 | REJECT: group helps | tested |
| drop volatility from logreg | 0.0143 | 0.00301 | 0.02661 | 2479 | REJECT: group helps | tested |
| drop indicators from logreg | -0.00091 | -0.00549 | 0.00302 | 2479 | INCONCLUSIVE | tested |
| drop structure from logreg | 0.01308 | 0.00359 | 0.02324 | 2479 | REJECT: group helps | tested |
| drop liquidity from logreg | -0.00523 | -0.01084 | -0.00038 | 2479 | ACCEPT: dropping helps | tested |
| drop ict_smc from logreg | 0.00765 | -0.00097 | 0.01644 | 2479 | INCONCLUSIVE | tested |
| drop fundamental from logreg | -0.00015 | -0.00953 | 0.0093 | 2479 | INCONCLUSIVE | tested |
| drop news from logreg | 0 | 0 | 0 | 2479 | INCONCLUSIVE | tested |
| drop history from logreg | -0.00516 | -0.01159 | 0.00044 | 2479 | INCONCLUSIVE | tested |

---
_Regenerated from measured data on 2026-12-20 18:05 UTC. Do not hand-edit numbers; add qualitative notes under 'Notes'._
