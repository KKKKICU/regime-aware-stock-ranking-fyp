# ACKNOWLEDGEMENT {.unnumbered}

[[USER: Write this page yourself, one page. The IR version can be reused and updated. Thank the supervisor, Ts. Mohammad Namazee Bin Mohd Nizam, for the meetings this semester; the second marker, Ms. Hairul Aysa Binti Abdul Halim Sithiq; the FYP manager, Ms. Nur Amira Abdul Majid, for the briefings; the university for LSEG Workspace terminal access; and family and friends.]]

# ABSTRACT {.unnumbered}

Self-directed investors can screen hundreds of large United States companies but have no repeatable way to check whether a stock-selection rule would have worked. This project, following CRISP-DM, develops and evaluates a monthly, regime-aware ranking system for the S&P 500. A point-in-time panel of 65,443 stock-months (2015–2026) was built from licensed LSEG data, with 38 price, fundamental and analyst features and an automated look-ahead test. A momentum-risk heuristic, Elastic Net, LambdaMART and four extension models were refitted each January and judged over 92 unseen months against pre-registered rules. Trend and volatility-target rules controlled exposure, and four reliability indicators were tested. No model ranked better than chance (best rank information coefficient 0.011, t = 0.75). The exposure rules reduced drawdowns without improving risk-adjusted return, and the reliability indicators were uninformative. Diagnostics trace the models' raw gains to a high-beta tilt, not skill. A single confirmation on an untouched 2006–2015 sample, including the 2008 crisis, repeated these conclusions; there, the exposure rules cut drawdowns by about 20 points. The results are delivered through a dashboard and a paper-trading pipeline. The project contributes a reproducible, leakage-tested evaluation framework supporting Sustainable Development Goal 9, Target 9.5.

*Keywords:* Stock Ranking, Machine Learning, Market Regime, Walk-Forward Validation, Point-in-Time Data, CRISP-DM

*SDG Goal 9: Build resilient infrastructure, promote inclusive and sustainable industrialization and foster innovation (Target 9.5: enhance scientific research and technological capabilities)*
