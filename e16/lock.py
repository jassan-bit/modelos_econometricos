"""Reconstruct E16 only from the development archive. No access to test observations."""
from engine import ROOT, C, CFG, load_json, save_json
from freeze import simplex
from evaluate import archive
from hashlib import sha256
import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import eye, hstack, vstack, csr_matrix

HOME=ROOT/'e16'
IDS=[14,13,9]

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def primal(X,y,c):
    n,m=X.shape
    mat=vstack([hstack([csr_matrix(X),eye(n),-eye(n)]),
                csr_matrix(np.r_[np.ones(m),np.zeros(2*n)])])
    solution=linprog(np.r_[np.zeros(m),np.full(n,c),np.full(n,1-c)],
                     A_eq=mat,b_eq=np.r_[y,1.],bounds=(0,None),method='highs-ds')
    assert solution.success
    return solution.fun/n

def mix(q,weights):
    return np.einsum('njk,kj->nk',q[:,IDS,:],np.asarray(weights))

def derive():
    frame,t,y,raw,q,_=archive('validation')
    assert len(t)==2154 and t.equals(pd.date_range('2024-01-01','2024-12-25',freq='4h',tz='UTC',inclusive='left'))
    assert np.isfinite(q).all() and np.array_equal(np.sort(raw,axis=2),q)
    assert np.array_equal(frame.model,np.tile(np.repeat([f'E{i}' for i in range(15)],2),len(t)))
    assert np.array_equal(frame.level,np.tile(C,15*len(t)))
    assert (frame.target-frame.origin==pd.Timedelta(hours=4)).all()
    assert np.array_equal(frame.loss_bp,y.repeat(30)) and pd.DatetimeIndex(frame.origin).equals(t.repeat(30))
    assert (frame.split=='validation').all() and (frame.status=='ok').all()
    weights={}; details=[]
    for variant in [f'B{i}' for i in range(1,6)]+['full','omit_E14','omit_E13','omit_E9']:
        n=int((t<pd.Timestamp(CFG['validation_blocks'][int(variant[1])],tz='UTC')).sum()) if variant.startswith('B') else len(t)
        ii=[i for i,j in enumerate(IDS) if variant!=f'omit_E{j}']
        w=np.zeros((2,3))
        for k,c in enumerate(C):
            X=q[:n,np.array(IDS)[ii],k]
            w[k,ii],info=simplex(X,y[:n],c)
            independent=primal(X,y[:n],c)
            assert abs(independent-info['pinball_bp'])<1e-8
            details.append(dict(variant=variant,level=c,n=n,E14=w[k,0],E13=w[k,1],E9=w[k,2],
                       training_score_bp=info['pinball_bp'],primal_gap_bp=abs(independent-info['pinball_bp']),
                       iterations=info['iterations']))
        weights[variant]=w.tolist()
    chosen=weights.pop('full')
    paths=[ROOT/'frozen/parameters.json',ROOT/'frozen/blend.json',ROOT/'config/design.json',
           HOME/'plan.md',HOME/'lock.py']+sorted((ROOT/'forecasts/validation').glob('bars_*.parquet'))
    fixed=dict(parent='ecb89ebd5e1fc1bb494841871fdddad36099d98d',components=IDS,levels=C.tolist(),
              weights=chosen,controls=weights,seed=42,training_origins=len(y),
              fingerprints={str(p.relative_to(ROOT)):digest(p) for p in paths})
    return fixed,pd.DataFrame(details)

def verify_lock():
    b=load_json(HOME/'freeze.json')
    assert b['components']==IDS and b['levels']==C.tolist()
    for key,value in b['fingerprints'].items():
        assert digest(ROOT/key)==value,key
    calc,log=derive()
    np.testing.assert_allclose(calc['weights'],b['weights'],atol=1e-9,rtol=0)
    for key in b['controls']:
        np.testing.assert_allclose(calc['controls'][key],b['controls'][key],atol=1e-9,rtol=0)
    return b

if __name__=='__main__':
    fixed,table=derive()
    if (HOME/'freeze.json').exists():
        verify_lock()
    else:
        save_json(HOME/'freeze.json',fixed)
        table.to_csv(HOME/'weights.csv',index=False)
    print(table.query("variant=='full'").to_string(index=False))
