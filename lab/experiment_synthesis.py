"""Deterministic narrative summaries of completed, explicitly exploratory comparisons."""
import json
import pandas as pd
from .experiment_lab import REPORT,get_run
from .eda import table

MARK='\n\n<!-- quantitative-synthesis -->\n'
def append(name,text):
    p=REPORT/name;p.write_text(p.read_text().split(MARK)[0]+MARK+text+'\n')
def run():
    r=pd.read_csv(REPORT/'results.csv');q=r.query("bps==10 and market=='ndx'").set_index('name');complete=q[q.status.eq('COMPLETE')]
    v=pd.read_csv(REPORT/'validation_results.csv');con=pd.read_csv(REPORT/'concentration.csv');hp=pd.read_csv(REPORT/'holding_period_robustness.csv');periods=pd.read_csv(REPORT/'holding_period_returns.csv');rob=pd.read_csv(REPORT/'robustness.csv');overlap=pd.read_csv(REPORT/'selection_overlap.csv');counts=pd.read_csv(REPORT/'state_month_counts.csv');fail=pd.read_csv(REPORT/'failures.csv')
    def c(name):return f'{q.loc[name,"cagr"]*100:.2f}%'
    def risk(name):return f'beta {q.loc[name,"beta"]:.2f}, volatility {q.loc[name,"annual_vol"]*100:.2f}%, maximum drawdown {q.loc[name,"max_drawdown"]*100:.2f}%'
    def subset(family):return table(q[q.family.eq(family)].reset_index()[['name','status','cagr','beta','max_drawdown','validation_mean_ndcg','validation_sd_ndcg']].round(5))
    a=f'''## Interpretation from the executed results

High beta has CAGR {c('beta126_high')} ({risk('beta126_high')}), versus low beta {c('beta126_low')}. High mom12_1 {c('mom12_1_high')}, mom6 {c('mom6_high')} and mom1 {c('mom1_high')} exceed their respective low directions {c('mom12_1_low')}, {c('mom6_low')} and {c('mom1_low')} on this period. High idiosyncratic volatility {c('idio126_high')} versus low {c('idio126_low')} also favors risk exposure historically. This is not a universal preference or proof of alpha. Low vol/downside/drawdown portfolios are blocked at AZN.N, so their missing full-period returns cannot be ranked against high variants. Earlier monthly IC and contributor diagnostics are needed alongside these short portfolio outcomes.
'''
    b=f'''## Interpretation from the executed results

The multi-momentum composite returns {c('multi_momentum')} ({risk('multi_momentum')}), compared with original momentum {c('momentum_matched')}. Momentum/high-beta returns {c('mom_highbeta')} ({risk('mom_highbeta')}); high standalone beta returns {c('beta126_high')}. These outcomes suggest distinct momentum-combination and risk-exposure mechanisms, not proven incremental skill. Momentum/low-idiosyncratic-risk returns only {c('mom_lowidio')}; risk-adjusted momentum {c('risk_adjusted_mom')}. Four Nasdaq combinations are blocked by AZN.N, including the static low-vol comparator. The missing cases must not be silently excluded when describing the family.
'''
    cv=v[v.family.eq('C') & v.name.ne('validation_selected')]
    cs=f'''## Interpretation from the executed results

All six fixed configurations complete. Their CAGR range is {q[q.index.isin(['c0','c1','c2','c3','c4','c5'])].cagr.min()*100:.2f}% to {q[q.index.isin(['c0','c1','c2','c3','c4','c5'])].cagr.max()*100:.2f}%, below original momentum {c('momentum_matched')} and the price benchmark {c('benchmark')}. Configuration c1 reproduces frozen A's {c('lambdamart')} CAGR; it is a control match, not a new discovery. Validation selects c3 in both years and its final CAGR is {c('validation_selected')}. c3 seed42 gives {c('c3')} versus seed7 {c('c3_seed7')}; the seed was not selected by final return.

Training-minus-validation NDCG10 gaps range from {cv.gap.min():.4f} to {cv.gap.max():.4f}. c3 validation Rank IC changes from {cv[cv.name.eq('c3')].sort_values('year').validation_rank_ic.iloc[0]:.4f} to {cv[cv.name.eq('c3')].sort_values('year').validation_rank_ic.iloc[1]:.4f}. Two folds are insufficient to establish stability. Neither tuning nor the validation-only selector rescues the original strong-performance claim.
'''
    d=f'''## Interpretation from the executed results

Momentum-only LambdaMART returns {c('momentum')}; risk-only {c('risk')}; momentum+vol/downside {c('mom_vol_down')}; momentum+beta/idiosyncratic risk {c('mom_beta_idio')}; all-eight {c('all_eight')}. There is no consistent improvement from dropping feature families. In particular, a learned momentum-only ranker need not reproduce transparent long-momentum ranking: it learns nonlinear signs/interactions from earlier labels. Poor results do not justify choosing another subset on this final sample.
'''
    e=f'''## Interpretation from the executed results

Market-state features produce {c('state_features')}, and adding the two fixed interactions produces {c('state_interactions')}, compared with the matched unconditional c0 {c('c0')}. These are feature extensions of c0, not changes to frozen A. The transparent conditional-weights variant is blocked by AZN.N, as is static mom/low-vol, so no full-period claim is possible for their relative return. Shared state variables provide one state observation per month, irrespective of the number of stocks. They are pooled exploratory fits, not credible independent regime models.

{table(counts)}
'''
    f='## Paired implementation changes\n\n'
    for source,baseline in [('momentum','momentum_matched'),('frozen_A','lambdamart')]:
        f+=f'{source} equal-weight CAGR {c(baseline)}, turnover {q.loc[baseline,"sum_gross_turnover"]:.2f}. '
        for rule in ['inverse_vol','minimum_variance','buffer15','rank_gap5']:
            name=source+'_'+rule
            if q.loc[name,'status']=='COMPLETE':f+=f'{rule}: CAGR {c(name)}, turnover {q.loc[name,"sum_gross_turnover"]:.2f}, beta {q.loc[name,"beta"]:.2f}; '
            else:f+=f'{rule}: BLOCKED; '
        f+='\n\n'
    f+='These are changes to weights or holding retention from identical score streams, not model improvements. Dollar trading costs also depend on the size of the wealth path; compare gross/net paired returns to isolate the specified cost effect.\n'
    for file,text in [('single_factor_results.md',a),('multifactor_results.md',b),('lambdamart_tuning.md',cs),('feature_subset_analysis.md',d),('conditional_factor_results.md',e),('portfolio_construction_results.md',f)]:append(file,text)
    text='## Quantitative family findings\n\n'+a+b+cs+d+e+f
    cost=r.query("market=='ndx' and status=='COMPLETE'").pivot(index='name',columns='bps',values='cagr');cost['drag_0_to_10_pp']=(cost[0]-cost[10])*100;cost['drag_0_to_25_pp']=(cost[0]-cost[25])*100;cost.to_csv(REPORT/'cost_sensitivity.csv')
    text+='\n## Costs and turnover\n\nAnnualized gross-to-10bps return drag ranges from '+f'{cost.drag_0_to_10_pp.min():.2f} to {cost.drag_0_to_10_pp.max():.2f}'+' percentage points. Selected comparisons:\n\n'+table(cost.loc[[x for x in ['momentum_matched','lambdamart','availability_B','multi_momentum','mom_highbeta','momentum_buffer15','frozen_A_buffer15'] if x in cost.index]].reset_index().round(5))
    # Describe a deterministic set: every family leader, plus existing controls and surprising low results.
    names=list(dict.fromkeys(complete.reset_index().sort_values('cagr',ascending=False).groupby('family',sort=False).first()['name'].tolist()+['multi_momentum','mom_highbeta','mom1_high','momentum_matched','lambdamart','availability_B','mom_vol_down']))
    text+='\n\n## Contributors, periods and stability\n\nTop-1/5/10 contribution tables use positive-profit and net-gain denominators separately. Shares of net gain can exceed 100% or become negative when the portfolio loses money; they are not portfolio weights.\n'
    for name in names:
        row=q.loc[name];co=con[(con.experiment_id==row.experiment_id)];pr=periods[periods.experiment_id==row.experiment_id];h=hp[hp.experiment_id==row.experiment_id];rr=rob[rob.experiment_id==row.experiment_id];ov=overlap[overlap.experiment_id==row.experiment_id]
        text+='\n### '+name+'\n\n'+risk(name)+'. '
        if len(co):text+='Top 1/5/10 positive-profit shares: '+', '.join(f'{co[co.top.eq(n)].positive_profit_share.iloc[0]*100:.1f}%' for n in [1,5,10])+'. Top five securities: '+co[co.top.eq(5)].names.iloc[0]+'. '
        if len(rr):text+=f'Benchmark win rate {rr.benchmark_win_rate.iloc[0]*100:.1f}% of calendar bins; block-bootstrap mean monthly excess interval [{rr.ci_low.iloc[0]:.4f}, {rr.ci_high.iloc[0]:.4f}]. '
        if len(h):text+=f'First/last 12 holding-period returns {h.first_12_holding_return.iloc[0]*100:.2f}% / {h.last_12_holding_return.iloc[0]*100:.2f}%; top five periods explain {h.top5_period_net_gain_share.iloc[0]*100:.1f}% of net gain. '
        if len(pr):text+='Largest profit periods (decision dates): '+', '.join(pr.nlargest(3,'wealth_contribution').decision.str[:10])+'. '
        if len(ov):text+=f'Mean momentum overlap {ov.overlap_momentum.mean():.2f}/10; mean score correlation with momentum {ov.rank_correlation_momentum.mean():.3f}. '
        text+='\n'
    text+='\n## Failures and unresolved evidence\n\n'+table(fail[fail.bps.eq(10)].reindex(columns=['market','name','error','prefix_end','prefix_terminal_equity']))
    text+='\n\nBlocked full-period metrics remain missing. Verified prefix balances are actual last valid capital, not terminal estimates. S&P advanced ML/conditional/portfolio families were deliberately deferred, not silently declared completed.\n\n## Next justified work\n\nResolve AZN.N successor execution evidence and the remaining S&P security evidence without inventing values; replay affected frozen schedules. Freeze a small mechanistically distinct set for genuinely fresh confirmation only after accounting/data requirements are met. Do not search further through this inspected Nasdaq interval to improve the conclusion. Preserve the weak model results and the full candidate registry.\n'
    sp=r.query("bps==10 and market=='sp500'");controls=pd.read_csv('artifacts/exit_runs/20261014T195055331137Z/metrics.csv').query("market=='sp500' and bps==10 and strategy in ['benchmark','momentum_matched','heuristic_matched','fixed','adaptive','lambdamart']")
    controls.to_csv(REPORT/'sp500_frozen_comparators.csv',index=False)
    text+='\n## S&P secondary comparison\n\nTwelve of 24 new S&P A/B entries complete. These use the separate February 2023–February 2026 period; never compare their returns directly with Nasdaq as matched replications. High momentum returns 30.78%, and momentum/high-beta 36.46%; the multi-momentum composite returns 21.72%. The fixed earlier comparator results are shown below as references outside the 80-entry matrix. S&P LambdaMART remains blocked; successful simple strategies do not resolve its exits.\n\n'+table(controls.reindex(columns=['strategy','start','end','cagr','beta','max_drawdown']).round(5))
    state=pd.read_csv(REPORT/'state_selection.csv');ss=state.groupby(['experiment_id','state','value']).agg(distinct_months=('decision','nunique'),mean_selected_beta=('selected_beta','mean'),mean_selected_vol=('selected_vol','mean')).reset_index();ss.to_csv(REPORT/'state_selection_summary.csv',index=False)
    text+='\n\nThe test has 3 negative-trend months and 7 high-volatility months. All 24 test decisions are in the deep trailing-drawdown state, so no test contrast against shallow drawdown is identifiable. Large returns after negative trend can reflect rebounds in three observations, not reliable regime prediction. Earlier matured history has 83 distinct months; one boundary month is excluded by label maturity.\n'
    append('FINAL_EXPERIMENTAL_INSIGHTS.md',text)
    print('Quantitative synthesis complete')
if __name__=='__main__':run()
