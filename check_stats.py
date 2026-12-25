"""Independent audit of the frozen two-period results. Does not call infer."""
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2, norm

ROOT = Path(__file__).resolve().parent
MODELS = [f'E{i}' for i in range(16)]
MAIN = {'E0','E1','E2','E3','E4','E6','E7','E8','E9','E10'}


def _adjust(values):
    p = list(values)
    if not all(0 <= x <= 1 for x in p):
        raise ValueError("Invalid p-value in audit")
    out = np.zeros(len(p))
    bound = 0.
    for remaining, j in zip(range(len(p), 0, -1), sorted(range(len(p)), key=p.__getitem__)):
        bound = max(bound, remaining*p[j])
        out[j] = min(bound, 1.)
    return out


def _stat(d, loc, size):
    """Explicit lag products, keeping the seven-day gap in physical time."""
    if np.all(d == 0):
        return 0., 1., 1., 1.
    a = np.zeros(size)
    a[loc] = d - d.mean()
    total = a.dot(a)
    for k in range(1,42):
        total += 2.*(42-k)/42.*a[:-k].dot(a[k:])
    if total <= 1.e-14*d.dot(d):
        raise ValueError("Degenerate nonzero contrast requires manual review")
    t = d.sum()/np.sqrt(total)
    return t, 2*norm.cdf(-abs(t)), norm.cdf(-t), norm.cdf(t)


def _ll(a, b, p=None):
    if p is None:
        p = b / (a+b)
    return (a*np.log1p(-p) if a else 0.) + (b*np.log(p) if b else 0.)


def _coverage(h, v, p):
    # Missing timestamps interrupt both transitions and lagged regressions.
    n, k = int(h.count()), int(h.sum())
    uc = 2*(_ll(n-k,k)-_ll(n-k,k,p))
    trans = pd.crosstab(h.shift(),h).reindex(index=[0,1],columns=[0,1],fill_value=0)
    a,b,c,d = trans.to_numpy().ravel()
    ind = 2*(_ll(a,b)+_ll(c,d)-_ll(a+c,b+d))
    valid = pd.concat([h,v]+[h.shift(k) for k in range(1,5)],axis=1).dropna().to_numpy()
    dy = valid[:,0]-p
    X = np.column_stack((np.ones(len(valid)),valid[:,1:]))
    # Same projection via orthogonal QR on uncentered VaR and raw hit lags.
    U, R = np.linalg.qr(X, mode='reduced')
    if np.linalg.matrix_rank(R)!=6:
        raise ValueError("Unexpected rank-deficient DQ design")
    dq = np.linalg.norm(U.T@dy)**2/(p*(1-p))
    ci = binomtest(k,n,p).proportion_ci()
    return dict(mean_var_bp=v.mean(),exceptions=k,expected=n*p,rate=k/n,
                rate_low=ci.low,rate_high=ci.high,p_exact=binomtest(k,n,p).pvalue,
                n00=a,n01=b,n10=c,n11=d,lr_uc=uc,lr_ind=ind,lr_cc=uc+ind,
                p_uc=chi2.sf(uc,1),p_ind=chi2.sf(ind,1),p_cc=chi2.sf(uc+ind,2),
                dq=dq,p_dq=chi2.sf(dq,6),dq_n=len(valid),dq_rank=6)


def check(table_dir=None):
    """Reconstruct T07, T08 and T12 from the test parquet files, read-only."""
    folder = Path(table_dir) if table_dir is not None else ROOT/'tables'
    replay = json.loads((ROOT/'audit/replay.json').read_text())
    if not replay['all_parameters_equal'] or replay['scored_test'] != 3564:
        raise ValueError("Frozen replay required")
    def table(name, keys, nrows):
        frame = pd.read_csv(folder/(name+'.csv'),float_precision='round_trip')
        if len(frame)!=nrows or not (frame.n==3564).all() or not frame.status.isin(['ok','exact_tie']).all():
            raise ValueError('Unexpected dimensions, status or sample size in '+name)
        return frame.set_index(keys,verify_integrity=True)
    cover = table('T07_coverage',['level','model'],32)
    pairs = table('T08_pairs',['level','model_i','model_j'],240)
    duel = table('T12_challenge',['level','rival'],30)
    base = pd.read_parquet(ROOT/'forecasts/test')
    calendar = pd.date_range('2025-01-01','2026-08-25',freq='4h',tz='UTC',inclusive='left')
    t = calendar[(calendar < pd.Timestamp('2025-12-25',tz='UTC')) |
                 (calendar >= pd.Timestamp('2026-01-01',tz='UTC'))]
    loc = calendar.get_indexer(t)
    target_idx = pd.MultiIndex.from_product([t,MODELS,[.95,.99]], names=['origin','model','level'])
    base = base.set_index(['origin','model','level'],verify_integrity=True)
    if len(base)!=len(target_idx) or len(base.index.symmetric_difference(target_idx)):
        raise ValueError("Forecast calendar or model identifiers differ from the protocol")
    data = base.loc[target_idx].reset_index()
    if not ((data.target-data.origin==pd.Timedelta(hours=4)) &
            (data.split=='test') & (data.status=='ok')).all():
        raise ValueError('Mismatched target or forecast status')
    if data.groupby('origin').loss_bp.nunique().max()!=1:
        raise ValueError('Outcome differs across models')
    loss = data.loss_bp.to_numpy()
    pred = np.sort(data.var_raw_bp.to_numpy().reshape(-1,2),axis=1).ravel()
    np.testing.assert_array_equal(pred,data.var_bp.to_numpy())
    np.testing.assert_array_equal(loss>pred,data.hit.to_numpy())
    c = data.level.to_numpy()
    scores = np.maximum(c*(loss-pred),(1-c)*(pred-loss))
    np.testing.assert_allclose(scores,data.pinball_bp,atol=1e-12,rtol=1e-13)
    diagnostics = {'max_abs_error':{},'origins':len(t),'records':len(data),
                   'calendar_gap_bars':len(calendar)-len(t),'coverage_rows':32,
                   'pairwise_tests':240,'primary_tests':20,'secondary_tests':10}
    def same(group, observed, reference):
        x,y = np.asarray(observed,dtype=float), np.asarray(reference,dtype=float)
        np.testing.assert_allclose(x,y,atol=1e-10,rtol=1e-10,err_msg=group)
        errors = diagnostics['max_abs_error']
        errors[group] = max(errors.get(group,0.),float(np.max(np.abs(x-y))))
    family = {'primary':[], 'secondary':[]}
    for j,level in enumerate([.95,.99]):
        s = scores.reshape(-1,16,2)[:,:,j]
        for i,name in enumerate(MODELS):
            v = pd.Series(pred.reshape(-1,16,2)[:,i,j],index=t).reindex(calendar)
            h = pd.Series(data.hit.to_numpy().reshape(-1,16,2)[:,i,j].astype(float),index=t).reindex(calendar)
            row = cover.loc[(level,name)]
            ref = _coverage(h,v,1-level)
            same('coverage',row[list(ref)],list(ref.values()))
            if row.dq_n!=3556 or row.n00+row.n01+row.n10+row.n11!=3562:
                raise ValueError('Gap incorrectly bridged')
        bi, saved = [], []
        for i,k in combinations(range(16),2):
            d = s[:,i]-s[:,k]
            dm,p,one,rev = _stat(d,loc,len(calendar))
            a = pairs.loc[(level,MODELS[i],MODELS[k])]
            same('pair_dm', [a.dm,a.mean_diff_bp,a.p_two], [dm,d.mean(),p])
            bi.append(p)
            saved.append(a.p_holm)
            if k==15:
                r = duel.loc[(level,MODELS[i])]
                key = 'primary' if MODELS[i] in MAIN else 'secondary'
                if r.family!=key:
                    raise ValueError('Wrong family for '+MODELS[i])
                ref = [dm,one,rev,d.mean(),100*(1-s[:,15].mean()/s[:,i].mean()),
                       s[:,i].mean(),s[:,15].mean()]
                same('challenge', [r.dm,r.p_one,r.p_reverse,r.gain_bp,r.gain_pct,
                                   r.score_rival_bp,r.score_e15_bp],ref)
                family[key].append((one,rev,d.mean(),r))
        same('pair_holm', saved, _adjust(bi))
    for key,items in family.items():
        pos,neg,gains,rows = zip(*items)
        adj,back = _adjust(pos),_adjust(neg)
        same(key+'_holm',[r.p_holm for r in rows],adj)
        same(key+'_reverse_holm',[r.p_holm_reverse for r in rows],back)
        decisions = ['favorable' if gain>0 and p<=.05 else
                     'adverse' if gain<0 and r<=.05 else 'inconclusive'
                     for gain,p,r in zip(gains,adj,back)]
        if decisions!=[r.decision for r in rows]:
            raise ValueError('Decision mismatch for '+key)
        diagnostics[key+'_decisions'] = {k:decisions.count(k)
            for k in ('favorable','adverse','inconclusive')}
    diagnostics['all_primary_wins'] = diagnostics['primary_decisions']['favorable']==20
    return diagnostics


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
