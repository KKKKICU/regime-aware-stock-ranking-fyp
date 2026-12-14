# Data not included

The market data come from LSEG Workspace under Asia Pacific University's licence, which does not allow
redistribution. This repository therefore leaves out:

- the raw LSEG workbooks and the tables parsed from them (`data/`);
- the point-in-time membership file and the per-stock feature panel;
- per-stock model scores, the dashboard data exports and the stored walk-forward results (`reports/fyp_final/dev/`,
  `reports/fyp_final/dashboard/`);
- the Alpaca paper-trading keys (`.env`; see `.env.example`).

What is included: all source code, the unit tests, the notebooks and their sources, the pre-registered protocols,
the results write-ups, the report figures and the Phase C summary tables. These contain aggregates only.

How the data were requested, extracted and checked is described in `reports/lseg_data_request/` and in
notebooks 01–02. The workbook builders in that folder recreate the exact extraction requests, so anyone with
LSEG Workspace access can rebuild the data. The data can be shown to the examiners on request.

The unit tests run without the data (see `README.md`).
