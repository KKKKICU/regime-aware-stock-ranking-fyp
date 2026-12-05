# Notebook execution repairs

The first execution stopped because Jupyter started with `notebooks/` as its working directory, so `lab` was not importable. The setup cell now locates the project root and inserts it into the module path. No data or model file changed.

The second execution stopped at a saved-score assertion because the frozen `lambdamart/predictions.csv` intentionally includes both `lambdamart` and the paired adaptive Elastic Net control. The new replay cell initially passed both models' rows to the LambdaMART JSON. Filtering `model == 'lambdamart'` gives exactly 100 January 2024 candidates and reproduces every saved score within 9.37e-17. This was a notebook selection error, not a frozen model mismatch. The final notebook executed top to bottom with zero cell errors.
