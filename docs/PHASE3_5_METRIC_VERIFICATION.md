# Phase 3.5 — Full model and metric audit

Land-cover transitions derived from proxy-supervised model predictions. Independent land-cover and change validation are unavailable.

The experiment crosses six label recipes, two years, five nominal budgets, ten seeds, two feature sets and three estimators. The independent ranked-prefix audit found 1080 eligible cells and 2520 unsupported cells. The unsupported cells failed at least one class rank requirement under the frozen 50 m spacing, block caps, and draw policy. This does not prove an optimum over all possible training samples. The experiment used 360 RF, 360 logistic regression and 360 k-NN fits. Each model predicts the identical fixed final points for its year. The audit checked prediction uniqueness, source labels, point and block IDs, fitting membership hashes, artifact IDs and the full confusion matrix. The archived score replay reproduces every class prediction.

Mean seed macro F1 weights each of ten separately evaluated fits equally. Pooled F1 computes one ratio from the sum of the ten confusion matrices. Median F1 reports the center of the ten fit scores. These estimands differ because F1 is nonlinear. Macro precision gives a zero contribution when a class has no predictions. Per-class precision in that case is undefined and recorded with a blank.

| method | year | budget | classifier | family | seed_count | macro_f1_mean | macro_f1_sd | macro_f1_median | pooled_macro_f1 | balanced_accuracy_mean | balanced_accuracy_sd |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| temporal | 2019 | 50 | rf | alphaearth | 10 | 0.934298 | 0.013779 | 0.934779 | 0.933864 | 0.97025 | 0.006118 |
| temporal | 2019 | 50 | rf | sentinel | 10 | 0.88928 | 0.012139 | 0.890341 | 0.888933 | 0.93361 | 0.007131 |
| temporal | 2019 | 100 | rf | alphaearth | 10 | 0.935329 | 0.01217 | 0.933473 | 0.935034 | 0.9725 | 0.005528 |
| temporal | 2019 | 100 | rf | sentinel | 10 | 0.89737 | 0.012355 | 0.898851 | 0.897028 | 0.938087 | 0.005823 |
| temporal | 2024 | 50 | rf | alphaearth | 10 | 0.919754 | 0.011994 | 0.924432 | 0.919345 | 0.969625 | 0.005239 |
| temporal | 2024 | 50 | rf | sentinel | 10 | 0.884986 | 0.022268 | 0.891064 | 0.883385 | 0.938482 | 0.010092 |
| temporal | 2024 | 100 | rf | alphaearth | 10 | 0.918826 | 0.009996 | 0.923362 | 0.918601 | 0.97 | 0.00493 |
| temporal | 2024 | 100 | rf | sentinel | 10 | 0.868667 | 0.015655 | 0.862946 | 0.86806 | 0.933875 | 0.007937 |

#### Exact discrepancy audit

```json
{
  "bootstrap": {
    "alpha_minus_sentinel_mean": 9.71445146547012e-17,
    "blocks": 0.0,
    "bootstrap_draws": 0.0,
    "bootstrap_seed": 0.0,
    "ci_2_5": 9.71445146547012e-17,
    "ci_97_5": 9.71445146547012e-17,
    "paired_seed_median": 9.71445146547012e-17,
    "paired_seed_sd": 9.8879238130678e-17,
    "seeds": 0.0,
    "usable_draws": 0.0
  },
  "class": {
    "f1": 1.1102230246251565e-16,
    "precision": 1.1102230246251565e-16,
    "predicted": 0.0,
    "recall": 1.1102230246251565e-16,
    "support": 0.0
  },
  "learning_curve": {
    "balanced_accuracy_mean": 3.3306690738754696e-16,
    "balanced_accuracy_sd": 1.3270634591222574e-16,
    "macro_f1_mean": 3.3306690738754696e-16,
    "macro_f1_sd": 1.214306433183765e-16,
    "seed_count": 0.0
  },
  "matrix": {
    "count": 0.0
  },
  "model": {
    "balanced_accuracy": 1.1102230246251565e-16,
    "macro_f1": 1.1102230246251565e-16,
    "overall_proxy_agreement": 1.1102230246251565e-16,
    "support": 0.0,
    "supported_classes": 0.0
  }
}
```

Largest absolute max-score replay difference was 6.66133815e-16. Reported timing measurements are archival measurements. The audit did not benchmark runtime.
