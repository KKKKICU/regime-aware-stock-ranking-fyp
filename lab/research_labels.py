"""Presentation-only corrections;never changes source identifiers or calculations."""
import pandas as pd

RETURN_QUALIFICATION=(
    'Return convention: legacy adjusted-price or “total-return” labels describe provider research units, '
    'not independently certified dividends, legal-share quantities or realised investment returns. '
    'LSEG PriceClose studies remain separate from Yahoo adjusted-price studies. '
    'Historical performance is exploratory and does not establish a superior or deployed model.'
)
E2_QUALIFICATION=(
    'E2 uses a negative-part co-moment proxy. It is not exact portfolio downside: '
    'clipping each stock return before aggregation differs from clipping the portfolio return. '
    'The later exact-downside experiment is separate; historical numbers are unchanged.'
)
ARCHIVE_QUALIFICATION=(
    'Archive/source table — not a matched strategy comparison. Rows may use different cohorts, '
    'dates, return conventions, targets or costs. Original values and identifiers remain available '
    'in the source download; no cross-row performance ranking is implied.'
)


def strategy_label(value):
    return str(value).replace('E2_semivariance','E2 negative-part co-moment proxy')


def display_frame(frame):
    """Copy-only label replacement;all numeric values and source frame remain unchanged."""
    result=frame.copy(deep=True)
    for key in ('name','strategy','experiment_id'):
        if key in result:result[key]=result[key].map(lambda v:strategy_label(v) if pd.notna(v) else v)
    return result


def has_proxy(frame):
    return any(frame[k].astype(str).str.contains('E2_semivariance',regex=False).any()
               for k in ('name','strategy','experiment_id') if k in frame)
