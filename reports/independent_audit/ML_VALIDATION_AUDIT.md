# Machine-learning and target audit

**Assessment:**selected prediction mathematics and chronology are independently supported;economic predictive validity remains blocked/conditional. No model was fitted or hyperparameter searched.

## Implemented families and exact distinctions

| Family | Code / definition | Evidence boundary |
|---|---|---|
| Momentum | `lab/engine.py:93`,baseline schedules:12–1sort;multi-momentum is contemporaneous signal-rank aggregation | A deterministic signal,not a fitted model or proof of superiority |
| Heuristic |50%momentum,20%trend,15%downside,10%volatility,5%drawdown percentile composite | Uses additional trend/mom3 fields;not identical inputs to compact learners |
| Fixed/adaptive Elastic Net | `lab/research.py:199` onward,training-only StandardScaler,penalised regression;annual selection and fixed/quarterly variants | Selected coefficient/scaler replay checked;constant-score months and alphabetical tie-breaking limit interpretation |
| Ridge | `lab/phase2.py:28–82`,alpha10,SVD,training weighted scaling and target normalisation | Manual matrix inference plus one independently reconstructed weighted normal-equation fit |
| Logistic | C1,lbfgs,2000iterations,seed42;target=positive **relative** return | Probability of beating benchmark label,not probability of making money |
| Random Forest |100trees,depth5,minleaf50,maxfeatures.75,bootstrap,seed42,n_jobs2 | Independent tree traversal including float32comparison semantics |
| MLP | One16-unit tanh layer,Adam,alpha.1,100iterations,no shuffle/no early stop,seed42 | Independent matrix/tanh forward pass |
| LambdaMART | Actual XGBRanker/rank:ndcg;original and later G1/ten-grade/early-stop/relative-feature variants are separate | Native saved-model replay;not a hand-coded stock list or generic regression |
| Huber/mixtures | `phase3_models.py`:robust linear comparator and validation-gated rank blend;`phase5.py:137`:static/online expert budgets | Inspected mechanisms,not all weights independently recalculated in this audit |
| Financial arms | `financial_experiment.py:21–92`:price;price+missingness;combined;financial+flags;flags-only | Training-only medians/scaling,NaN tree routing,availability controls;restricted cohorts |

Core price inputs:COMPACT=`mom12_1,mom6,mom1,vol63,downside63,drawdown252,beta126,idio126`. Training labels are next-execution-close to next-execution-close stock return minus the aligned benchmark. Nasdaq price learners commonly subtract SPX for training;native NDX comparisons are separate. A common benchmark subtraction preserves monthly ordering but changes a pooled regression target. Do not describe all targets as absolute stock returns.

## Independent execution

- 2471first-group predictions across eight Phase2market/family cases plus frozen Nasdaq LambdaMART reproduce from persisted parameters/native trees (`prediction_recomputation.csv`). These are inference checks,not replicated model training or independent labels.
- 128 Phase 2fit records have maximum label end strictly before recorded fit cutoff (`chronology_checks.csv`). Records alone are not proof every training row was correct.
- One S&P Ridge outer fit reconstructed from45541matured rows/92 months:training maximum label end2023-10-02 precedes2023-10-31cutoff. Recomputed weighted scaler mean error2.22e-16;penalised normal-equation coefficient error1.18e-15. No call to model.fit was used.
- Fixed and later adaptive EN coefficient/scaler replays are in `elastic_net_prediction_checks.csv`.
- The 99-candidate first saved LambdaMART group gives independently computed Spearman IC0.3153458787 and tie-aware five-grade NDCG@10 0.6374632331,matching the implementation. Diagnostic five-grade NDCG is deliberately different from ten-grade training labels;the metric must state its gain/grade convention.

## Purging,selection and contamination

`research.split_history` requires at least60purged training months plus12earlier validation months;label_end is strictly before the boundary. Phase2models use fixed settings and quarterly updates;later rankers have separately registered earlier stopping and feature tests. `phase5.expert_budget` uses feedback.end < decision and a twelve-matured-period warmup. These inspected paths do not show a future-label training defect;this audit does **not** prove absence of leakage in every historical workflow.

Repeated inspected outer periods are **exploratory** despite technically chronological fits. Human/model-family/feature/label/risk choices made after viewing these dates undermine untouched-confirmation claims. More fits,cost scenarios or registered entries are not additional independent samples. Do not run another search to recover a preferred result.

## Cohort-dependent labels and incomplete outcomes

Relevance grades depend on the month's candidate target distribution. On the same saved99-stock group,an outcome-independent alphabetical32-stock diagnostic changes the five-grade labels of9retained stocks. That is expected mathematics,not a bug fixed by transporting full-universe labels. Frozen scores may be evaluated on matched common candidates with newly explicit common outcome labels,but old training objectives/populations are not interchangeable.

Rank IC/NDCG omit unknown outcomes,which may be nonrandom around delistings. Candidate retention for prediction is separate from matured-labelled training admission. NDCG tie expectation is not the same realised portfolio as alphabetical score-tie selection. A high graded ranking metric does not prove correct Top10,gross return prediction or reliable allocation.

## Unverified work

Every historical fit,full counterfactual leakage testing,all hyperparameter/prospective-selection provenance and economic correctness of every label were not independently re-executed. Financial availability flags can encode issuer/sample-selection patterns.Annual accounting data versus monthly labels may be weakly aligned;the existing mixed/negative value-added evidence does not establish fundamentals useless. Regime,ranking,weighting and availability effects must remain separate.

Official [XGBoost terminology](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html) supports calling rank:ndcg LambdaMART. The [approved-report comparison](../methodology/lambdamart_report_vs_code_audit.md) remains a historical checkpoint;later implementations must be described separately.
