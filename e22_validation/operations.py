"""Prospective-only operations, NOT activated. No network calls or model fitting.
Manual public-market-data input, separate external timestamp receipts required.
"""
from pathlib import Path
import sys,json,gzip,hashlib,argparse
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(P))
from e19.model import predict as e19
from e20.model import predict as e20
from e21.model import predict as e21
from e22_2.replay import state
from statistics import pinball,analyze,C
ENABLE_PROSPECTIVE=False # design gate not met; change only in a separately approved, reviewed commit
BAR=pd.Timedelta('4h');FILE_CUTOFF=pd.Timestamp('2026-12-25',tz='UTC')
MODELS=['E19','E20','E21','E22-S']
FIELDS=['r','rv','rv12','rv6','rv3','r12','r6','neg','bpv','maxsq','abs5']
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def verify_locked():
    for line in (P/'INPUT_SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ',1)
        if sha(ROOT/f)!=h:raise ValueError('changed locked input '+f)
def read_params():
    e19p=json.loads((ROOT/'e19/freeze.json').read_text())['models'];e20p=json.loads((ROOT/'e20/freeze.json').read_text())
    a=json.loads(gzip.decompress((ROOT/'e22_1/final_development_parameters.json.gz').read_bytes()))['sensitivity']
    assert a['scale']['spec']==['HF',1.,.8,'empirical'] and a['dynamics']['candidate']=='A10'
    return e19p,e20p,a
def historical():
    return pd.concat([pd.read_parquet(ROOT/'e19/development.parquet')]+[pd.read_parquet(p) for p in sorted((ROOT/'e19/inputs').glob('bars_*.parquet'))])
def validate_bars(d):
    if list(d.columns)!=FIELDS or not isinstance(d.index,pd.DatetimeIndex) or d.index.tz is None or str(d.index.tz)!='UTC' or not d.index.is_unique or not d.index.is_monotonic_increasing or not np.isfinite(d.to_numpy()).all() or not (d.rv>0).all():raise ValueError('invalid 4h inputs')
    post=d.index[d.index>=pd.Timestamp('2024-12-25',tz='UTC')]
    if not post.equals(pd.date_range(pd.Timestamp('2024-12-25',tz='UTC'),post[-1],freq=BAR)):raise ValueError('incomplete post-development calendar')
def all_predict(d,params):
    validate_bars(d);a,b,c=params;t=d.index[d.index>=pd.Timestamp('2024-12-25',tz='UTC')]
    _,q19=e19(d,t,a)
    z=e20(d,b);assert pd.DatetimeIndex(z.origin).equals(t.repeat(2))
    q20=np.sort(z.var_raw_bp.to_numpy().reshape(-1,2),axis=1)
    z=e21(d,b);assert z.index.equals(t)
    q21=z[['var95','var99']].to_numpy()
    qS=state(d,t,c)[4]
    q=np.stack([q19,q20,q21,qS],axis=1)
    assert np.isfinite(q).all() and (q>0).all() and (q[:,:,0]<=q[:,:,1]).all()
    return t,q
def one_origin(history,origin,params):
    """Input stops strictly before origin; sentinel is not a realization."""
    if history.index[-1]+BAR!=origin or origin!=origin.floor('4h'):raise ValueError('incomplete history or off-calendar origin')
    sentinel=history.iloc[[-1]].copy();sentinel.index=pd.DatetimeIndex([origin],name=history.index.name)
    t,q=all_predict(pd.concat([history,sentinel]),params)
    assert t[-1]==origin
    return q[-1]
def utc(v):
    x=pd.Timestamp(v)
    if x.tz is None:raise ValueError('timezone required')
    return x.tz_convert('UTC')
def read_activation(path):
    if not ENABLE_PROSPECTIVE:raise ValueError('NOT_ACTIVATED: power, inference and live data gates are not closed')
    a=json.loads(Path(path).read_text())
    if a.get('status')!='APPROVED_ACTIVE' or not a.get('director_approval_reference') or not a.get('size_validation_reference') or not a.get('power_approval_reference') or not a.get('external_timestamp_reference') or not a.get('collector_verified_reference'):raise ValueError('activation gates not satisfied')
    if a.get('locked_inputs_sha256')!=sha(P/'INPUT_SHA256SUMS') or a.get('code_sha256')!=sha(P/'operations.py') or a.get('inference_sha256')!=sha(P/'statistics.py') or a.get('collector_sha256')!=sha(P/'collector.py'):raise ValueError('wrong code/parameter lock')
    stop,start=utc(a['stop_exclusive']),utc(a['start'])
    registered=utc(a['registered_at'])
    if start<=FILE_CUTOFF or start<=registered or start!=start.floor('4h') or stop!=stop.floor('4h') or type(a['n'])!=int or a['n']<42*52 or a['n']%42 or stop-start!=a['n']*BAR:raise ValueError('invalid fixed independent calendar')
    # External references must be independently checked by reviewer; this code cannot authenticate strings.
    return a,start,stop
def emit(activation,prefix_file,origin,outdir):
    verify_locked();a,start,stop=read_activation(activation);o=utc(origin)
    if not start<=o<stop:raise ValueError('not active scheduled origin')
    now=pd.Timestamp.now(tz='UTC')
    if not o<=now<o+pd.Timedelta(minutes=10):raise ValueError('emission must be within ten minutes of origin')
    base=historical();new=pd.read_parquet(prefix_file)
    if new.empty or new.index[0]!=FILE_CUTOFF or new.index[-1]+BAR!=o or not new.index.equals(pd.date_range(FILE_CUTOFF,o,freq=BAR,inclusive='left')):raise ValueError('extension must stop at previous closed bar')
    q=one_origin(pd.concat([base,new]),o,read_params())
    now=pd.Timestamp.now(tz='UTC')
    if now>=o+pd.Timedelta(minutes=10):raise ValueError('forecast calculation missed emission deadline')
    rec=dict(origin=str(o),target=str(o+BAR),created_at=str(now),source_last_bar_end=str(o),extra_input_sha256=sha(prefix_file),activation_sha256=sha(activation),inputs_lock_sha256=sha(P/'INPUT_SHA256SUMS'),operations_sha256=sha(P/'operations.py'),quantiles={m:q[j].tolist() for j,m in enumerate(MODELS)})
    outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
    name=outdir/(o.strftime('%Y%m%dT%H%MZ')+'.json')
    with name.open('x') as out:out.write(json.dumps(rec,sort_keys=True,allow_nan=False)+'\n')
    print('Local record created. Publish before target and preserve independent receipt for exact SHA256:',name,sha(name))
def evaluate(activation,ledger,receipts_file,outcomes_file,outdir):
    verify_locked();a,start,stop=read_activation(activation)
    if pd.Timestamp.now(tz='UTC')<stop:raise ValueError('no interim scoring before fixed terminal time')
    dates=pd.date_range(start,stop,freq=BAR,inclusive='left');assert len(dates)==a['n']
    files=sorted(Path(ledger).glob('*.json'))
    if len(files)!=len(dates):raise ValueError('incomplete or extra forecast ledger; confirmation invalid')
    receipts=pd.read_csv(receipts_file);outcomes=pd.read_parquet(outcomes_file)
    if list(outcomes.columns)!=['origin','loss_bp','observed_at','source_sha256'] or len(outcomes)!=len(dates) or not pd.DatetimeIndex(pd.to_datetime(outcomes.origin,utc=True)).equals(dates):raise ValueError('outcomes not complete or correctly aligned')
    if list(receipts.columns)!=['origin','record_sha256','received_at','external_receipt_ref'] or len(receipts)!=len(dates) or not pd.DatetimeIndex(pd.to_datetime(receipts.origin,utc=True)).equals(dates):raise ValueError('receipt manifest incomplete')
    predictions=[]
    for j,(o,path) in enumerate(zip(dates,files)):
        rec=json.loads(path.read_text());created=utc(rec['created_at']);received=utc(receipts.iloc[j].received_at);observed=utc(outcomes.iloc[j].observed_at)
        if utc(rec['origin'])!=o or utc(rec['target'])!=o+BAR or utc(rec['source_last_bar_end'])!=o or not o<=created<=received<o+pd.Timedelta(minutes=10) or observed<o+BAR:raise ValueError('invalid emission, publication or outcome timing')
        if rec['activation_sha256']!=sha(activation) or rec['inputs_lock_sha256']!=sha(P/'INPUT_SHA256SUMS') or rec['operations_sha256']!=sha(P/'operations.py') or not isinstance(rec['extra_input_sha256'],str) or len(rec['extra_input_sha256'])!=64 or receipts.iloc[j].record_sha256!=sha(path) or not isinstance(receipts.iloc[j].external_receipt_ref,str) or not receipts.iloc[j].external_receipt_ref.strip() or not isinstance(outcomes.iloc[j].source_sha256,str) or len(outcomes.iloc[j].source_sha256)!=64:raise ValueError('unverified/changed forecast or missing receipt/source')
        q=np.array([rec['quantiles'][m] for m in MODELS]);assert q.shape==(4,2) and np.isfinite(q).all() and (q>0).all() and (q[:,0]<=q[:,1]).all();predictions.append(q)
    q=np.array(predictions);y=outcomes.loss_bp.to_numpy();assert np.isfinite(y).all()
    s=pinball(y[:,None],q);d=np.concatenate([s[:,j]-s[:,3] for j in range(3)],axis=1)
    tables=[]
    for lag in [3,1,7]:
        for j,row in enumerate(analyze(d,lag)):
            r=j//2;k=j%2;b=s[:,r,k].mean();mc=s[:,3,k].mean()
            tables.append(dict(lag=lag,**row,rival_pinball_bp=b,candidate_pinball_bp=mc,gain_pct=100*(b-mc)/b))
    frame=pd.DataFrame(tables);summary=[]
    for j,m in enumerate(MODELS):
        for k,c in enumerate(C):summary.append(dict(model=m,level=c,n=len(y),pinball_bp=s[:,j,k].mean(),hits=int((y>q[:,j,k]).sum()),expected=len(y)*(1-c),mean_var_bp=q[:,j,k].mean()))
    out=Path(outdir);out.mkdir(exist_ok=False,parents=True);frame.to_csv(out/'contrasts.csv',index=False);pd.DataFrame(summary).to_csv(out/'metrics.csv',index=False)
    f=pd.DataFrame({'origin':dates,'loss_bp':y})
    for j,m in enumerate(MODELS):
        for k,l in enumerate([95,99]):f[f'{m}_q{l}']=q[:,j,k];f[f'{m}_pinball{l}']=s[:,j,k]
    f.to_parquet(out/'scored_panel.parquet',index=False)
    numerical=bool(frame.query('lag==3').favorable.all())
    (out/'decision.json').write_text(json.dumps(dict(n=len(y),six_positive_holm_significant=numerical,external_timestamp_audit_required=True,confirmatory_status='CONDITIONAL_PENDING_EXTERNAL_RECEIPT_AND_SOURCE_VERIFICATION',note='No economic significance or publication claim.'),indent=2)+'\n')
    print('Terminal computation complete; independent provenance verification required.')
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    e=sub.add_parser('emit');e.add_argument('activation');e.add_argument('prefix_file');e.add_argument('origin');e.add_argument('outdir')
    t=sub.add_parser('evaluate');t.add_argument('activation');t.add_argument('ledger');t.add_argument('receipts');t.add_argument('outcomes');t.add_argument('outdir')
    x=p.parse_args()
    if x.mode=='emit':emit(x.activation,x.prefix_file,x.origin,x.outdir)
    else:evaluate(x.activation,x.ledger,x.receipts,x.outcomes,x.outdir)
if __name__=='__main__':main()
