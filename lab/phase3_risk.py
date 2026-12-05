"""Point-in-time market states and next-close exposure orders; no price filling."""
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import joblib
from .accounting import execute
from .exit_accounting import ExitBook
from .engine import EvaluationError
from .lambdamart_paths import write,sha

POLICIES=('full','fixed50','trend_monthly','trend_daily','breadth_daily','drawdown_daily','agreement_daily','learned_monthly')
STATE=['return63','vol63','drawdown252','breadth200']

def market_states(prices,members,native):
    p=prices[native];r=p.pct_change(fill_method=None)
    ma=prices.rolling(200,min_periods=200).mean();valid=prices.notna().rolling(200,min_periods=200).sum().eq(200)
    dates=prices.index[(prices.index>=members.start)&(prices.index<=members.end)];rows=[]
    for date in dates:
        x=p.loc[:date].tail(253)
        if len(x)<253 or x.isna().any():continue
        names=sorted(set(members.members(date))&set(prices.columns))
        have=[n for n in names if valid.at[date,n] and np.isfinite(prices.at[date,n])]
        breadth=float((prices.loc[date,have]>=ma.loc[date,have]).mean()) if have else np.nan
        rows.append(dict(date=date,return63=x.iloc[-1]/x.iloc[-64]-1,vol63=float(r.loc[:date].tail(63).std()*np.sqrt(252)),
            drawdown252=float(x.iloc[-1]/x.max()-1),breadth200=breadth,members=len(names),breadth_observed=len(have),
            close=float(x.iloc[-1]),ma150=float(x.tail(150).mean()),ma200=float(x.tail(200).mean()),ma250=float(x.tail(250).mean())))
    return pd.DataFrame(rows).set_index('date')

def loss_head(states,base,prices,native,folder):
    """One native market outcome per month. Each outer fit has earlier gate only."""
    folder.mkdir(parents=True);examples=[]
    for a,b in zip(base[:-1],base[1:]):
        if a['decision'] not in states.index:continue
        examples.append(dict(decision=a['decision'],label_end=b['execution'],
            loss=int(prices.at[b['execution'],native]/prices.at[a['execution'],native]-1<0),**states.loc[a['decision'],STATE].to_dict()))
    data=pd.DataFrame(examples);data.to_csv(folder/'monthly_examples.csv',index=False)
    return data

def market_predictions(examples,states,cutoffs,folder):
    """Annual gates; fixed target threshold and no hyperparameter selection."""
    folder.mkdir(parents=True)
    rows=[];records=[];gates=[]
    for year,dates in pd.Series(cutoffs).groupby(lambda i:pd.Timestamp(cutoffs[i]).year):
        dates=list(dates);cutoff=pd.Timestamp(dates[0]);available=examples.loc[examples.label_end.lt(cutoff)].sort_values('decision')
        active=False;model=None;scaler=None
        if len(available)>=49:
            valid=available.tail(12);first=valid.decision.min();train=available.loc[available.label_end.lt(first)&available.decision.lt(first)]
            if len(train)>=36 and train.loss.nunique()==2:
                scaler=StandardScaler().fit(train[STATE]);model=LogisticRegression(C=1.,solver='lbfgs',l1_ratio=0.,max_iter=2000,random_state=42)
                model.fit(scaler.transform(train[STATE]),train.loss);p=model.predict_proba(scaler.transform(valid[STATE]))[:,1]
                prior=float(train.loss.mean());y=valid.loss.to_numpy();eps=1e-12
                ll=lambda z:float(-np.mean(y*np.log(np.clip(z,eps,1-eps))+(1-y)*np.log(np.clip(1-z,eps,1-eps))))
                brier=float(np.mean((p-y)**2));pb=float(np.mean((prior-y)**2));active=brier<pb and ll(p)<=ll(np.full(len(y),prior))
                path=folder/f'validation_{year}.joblib';joblib.dump(dict(model=model,scaler=scaler),path)
                records.append(dict(path=str(path),sha256=sha(path),kind='validation',cutoff=str(first),max_label_end=str(train.label_end.max()),
                    training_decisions=[str(x) for x in train.decision],score_decisions=[str(x) for x in valid.decision]))
                gates.append(dict(year=int(year),cutoff=str(cutoff),train=len(train),validation=len(valid),brier=brier,prior_brier=pb,
                    logloss=ll(p),prior_logloss=ll(np.full(len(y),prior)),active=bool(active)))
                scaler=StandardScaler().fit(available[STATE]);model=LogisticRegression(C=1.,solver='lbfgs',l1_ratio=0.,max_iter=2000,random_state=42)
                model.fit(scaler.transform(available[STATE]),available.loss)
                path=folder/f'outer_{year}.joblib';joblib.dump(dict(model=model,scaler=scaler),path)
                records.append(dict(path=str(path),sha256=sha(path),kind='outer',cutoff=str(cutoff),max_label_end=str(available.label_end.max()),
                    training_decisions=[str(x) for x in available.decision],score_decisions=[str(x) for x in dates]))
        if model is None:gates.append(dict(year=int(year),cutoff=str(cutoff),active=False,reason='insufficient purged36+12 or classes'))
        for date in dates:
            probability=float(model.predict_proba(scaler.transform(states.loc[[date],STATE]))[0,1]) if model is not None else None
            trend=float(states.at[date,'close']>=states.at[date,'ma200'])
            rows.append(dict(decision=date,probability=probability,active=bool(active),desired=float(probability<=.5) if active else trend,year=int(year)))
    write(folder/'fits.json',records);write(folder/'gates.json',gates)
    predictions=pd.DataFrame(rows);predictions.to_csv(folder/'predictions.csv',index=False);return predictions

def desired(policy,state,previous,monthly,learned=None,ma=200):
    trend=float(state['close']>=state[f'ma{ma}'])
    if policy=='full':return 1.
    if policy=='fixed50':return .5
    if policy in ('trend_daily','trend_monthly'):return trend
    if policy=='breadth_daily':return 0. if state['breadth200']<.4 else 1. if state['breadth200']>.6 else previous
    if policy=='drawdown_daily':return .5 if state['drawdown252']<=-.15 else 1. if state['drawdown252']>=-.05 else previous
    if policy=='agreement_daily':return float(trend and state['breadth200']>=.4)
    if policy=='learned_monthly':return float(learned)
    raise ValueError(policy)

def plan_orders(prices,base,states,policy,bps,members,events,learned=None,delay=1,ma=200):
    """Simulate a planning share ledger, then replay all orders in the established engine.

    Signal knows only decision-close state. Midmonth orders are proportional; full
    cash restoration uses last monthly basket drift, with membership/terminal checks.
    Delay2 is separately labelled: no retiming is smuggled into the next-close engine.
    """
    if delay not in (1,2):raise ValueError('bounded execution delay')
    monthly={r['decision']:r for r in base[:-1]};end=base[-1]['execution']
    dates=prices.loc[base[0]['decision']:end].index;all_dates=prices.index
    shares={};cash=1.;book=ExitBook(events);prev=None;pending={};schedule=[];signals=[];preview=[]
    last_names=[];anchors={};state_exposure=1.
    learn={} if learned is None else dict(zip(pd.to_datetime(learned.decision),learned.desired))
    for date in dates:
        if date==end:pending.clear()
        previous=prev;prev=date
        try:shares,cash,_,_=book.apply(date,previous,shares,cash,prices)
        except ValueError as exc:raise EvaluationError(str(exc)) from exc
        if any(s not in prices or not np.isfinite(prices.at[date,s]) or prices.at[date,s]<=0 for s in shares):
            error=EvaluationError(f'{date.date()} missing held price in planner');error.failure_date=str(date.date());raise error
        old={s:n*prices.at[date,s] for s,n in shares.items()};pre=cash+sum(old.values())
        if date in pending:
            action=pending.pop(date);names=action.get('names')
            if names is not None:
                last_names=names;anchors={s:float(prices.at[date,s]) for s in names}
                relative={s:1/len(names) for s in names}
            elif old:relative={s:v/sum(old.values()) for s,v in old.items()}
            else:
                marks={s:float(prices.at[date,s])/anchors[s] for s in last_names}
                relative={s:v/sum(marks.values()) for s,v in marks.items()}
            e=action['exposure']
            # No fictitious execution after an unanticipated terminal event.
            if e and any(book.terminated(s,date) for s in relative):raise EvaluationError(f'{date.date()} terminated scheduled entry')
            target={s:w*e for s,w in relative.items() if e};target['CASH']=1-e
            order=execute(pre,old,target,bps);cash=order['cash'];shares={s:v/prices.at[date,s] for s,v in order['stock_values'].items()}
            schedule.append(dict(decision=action['decision'],execution=date,top=sorted(target.keys()-{'CASH'}),eligible=sorted(target.keys()-{'CASH'}),
                variant_weights=target,reason=action['reason'],information_decision=action['information_decision']))
            pre=order['post']
        if date>=base[0]['execution']:preview.append(dict(date=date,equity=pre,cash=cash))
        if date==end:break
        is_monthly=date in monthly
        if date not in states.index:continue
        if (policy.endswith('_monthly') or policy in ('full','fixed50')) and not is_monthly:continue
        wanted=desired(policy,states.loc[date],state_exposure,is_monthly,learn.get(date),ma)
        state_exposure=wanted
        actual=sum(shares.get(s,0)*prices.at[date,s] for s in shares)/pre
        names=list(monthly[date]['top']) if is_monthly else list(shares) if shares else last_names
        nonmembers=sorted(set(names)-members.members(date))
        if names and names[0].startswith('.'):nonmembers=[] # Native-index stress instrument, not stock membership.
        terminated=[s for s in names if book.terminated(s,date)]
        blocked=bool(wanted>actual+1e-10 and (nonmembers or terminated))
        trade=(is_monthly or abs(wanted-actual)>.10) and not blocked
        if pending and not is_monthly:trade=False
        # Binary/half-risk states: threshold prevents small drift-maintenance trades.
        if trade:
            execution=all_dates[all_dates.get_loc(date)+delay]
            if execution<end:
                # The engine's strict next-session rule is retained: on delay2,
                # order date is next session but information_decision remains original.
                effective_decision=all_dates[all_dates.get_loc(execution)-1]
                pending[execution]=dict(decision=effective_decision,information_decision=date,exposure=wanted,
                    names=list(monthly[date]['top']) if is_monthly else None,reason='monthly' if is_monthly else 'risk')
        signals.append(dict(decision=date,policy=policy,desired=wanted,actual=actual,monthly=is_monthly,trade=trade,
            blocked_increase=blocked,nonmembers=';'.join(nonmembers),terminated=';'.join(terminated),**states.loc[date].to_dict()))
    # Keep terminal valuation timestamp; endpoint row is never executed.
    if schedule and schedule[0]['execution']>base[0]['execution']:
        schedule.insert(0,dict(base[0],top=[],eligible=[],variant_weights={'CASH':1.},reason='initial_cash',information_decision=base[0]['decision']))
    schedule.append(dict(base[-1],variant_weights={'CASH':1.},reason='endpoint'))
    if len(schedule)<2:raise EvaluationError('no executable initial order')
    return schedule,pd.DataFrame(signals),pd.DataFrame(preview).set_index('date')
