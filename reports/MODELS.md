# Planned controlled model comparison

No learned model was trained because the real 40-name panel was unavailable. These are frozen candidate settings, not results.

All rankers would use the same eligible stock-month rows, twelve features in `DATA_DICTIONARY.md`, within-month feature percentile ranks, execution/exit target and chronological boundaries. Each training label must end strictly before the next fitting boundary. The heuristic is fixed at 50/20/15/10/5; no ensemble is assumed.

| Model | Frozen candidate specification | Status |
|---|---|---|
| Elastic Net | StandardScaler fitted on training rows only; alpha 0.0001/0.001/0.01/0.1; l1 ratio 0.1/0.5/0.9; max_iter 20000; tol 0.0001 | Deferred |
| XGBoost regression | squared error, hist, two threads, seed 42; depth 2/3; learning rate 0.03/0.1; min child weight 5/20; subsample and column sample 0.8; lambda 10; at most 500 trees, 30-round validation early stopping | Deferred |
| LambdaMART | grouped monthly queries, quintile relevance 0–4 with tied outcomes kept together; rank:ndcg, validation ndcg@10; same structural grid and early stopping | Deferred |

Development: train 2011–2015/validate 2016/test 2017, expanding annually through train 2011–2021/validate 2022/test 2023. Freeze hyperparameters on 2023 validation, refit from eligible labels ending before 2024-01-01, and hold model fixed over 2024–2025. January 2026 prices supply the December 2025 label buffer. If historical coverage is inadequate, a separately labelled shorter experiment is required. No missing fold was silently shifted.

Planned metrics: monthly rank IC and NDCG@10, regression MAE/RMSE for applicable models, top-ten SPY-relative return, overlap, coverage, daily marked portfolio equity, costs, turnover and concentration. Test metrics cannot be produced until actual data and trained models exist.
