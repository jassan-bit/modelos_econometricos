#!/usr/bin/env python3
"""Retrieve the exact archived 5-minute inputs, not a new sample.
Never overwrite an existing file or accept a nonmatching checksum.
No model training, prediction, simulation, or alteration.
"""
import argparse, csv, hashlib, json, time, urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--workers',type=int,default=6)
    a=p.parse_args()
    rows=list(csv.DictReader(a.manifest.open(newline='',encoding='utf-8')))
    expected=[f'{y}-{m:02d}' for y in range(2023,2027) for m in range(1,12 if y==2026 else 13)]+[f'2026-12-{i:02d}' for i in range(1,25)]
    if [r['date'] for r in rows]!=expected: raise ValueError('Unexpected dates')
    a.cache.mkdir(parents=True,exist_ok=True)
    def fetch(r):
        key=r['date']; name=f'BTCUSDT-5m-{key}.zip'
        url=f"https://data.binance.vision/data/spot/{'monthly' if len(key)==7 else 'daily'}/klines/BTCUSDT/5m/{name}"
        if r['url']!=url or r['interval']!='5m': raise ValueError('Unexpected archive URL')
        path=a.cache/name; expected_bytes=int(r['bytes']); expected_sha=r['sha256']
        origin='cache' if path.exists() else 'download'
        entry=dict(date=key,file=name,url=url,expected_bytes=expected_bytes,expected_sha256=expected_sha,origin=origin)
        try:
            if path.exists(): data=path.read_bytes()
            else:
                for retry in range(3):
                    try:
                        with urllib.request.urlopen(url,timeout=60) as response:
                            if response.status!=200: raise IOError(f'HTTP {response.status}')
                            data=response.read(expected_bytes+1)
                        break
                    except Exception:
                        if retry==2: raise
                        time.sleep(2*(retry+1))
            observed=hashlib.sha256(data).hexdigest()
            ok=(len(data)==expected_bytes and observed==expected_sha and data.startswith(b'PK'))
            if ok and origin=='download':
                with path.open('xb') as f:f.write(data)
            entry.update(status='PASS' if ok else 'MISMATCH',actual_bytes=len(data),actual_sha256=observed)
        except Exception as e: entry.update(status='ERROR',error=f'{type(e).__name__}: {e}')
        print(key,entry['status'],entry.get('actual_bytes',''),flush=True)
        return entry
    with ThreadPoolExecutor(max_workers=a.workers) as pool: res=list(pool.map(fetch,rows))
    summary={s:sum(r['status']==s for r in res) for s in ['PASS','MISMATCH','ERROR']}
    out=dict(manifest_sha256=hashlib.sha256(a.manifest.read_bytes()).hexdigest(),summary=summary,total_verified_bytes=sum(r.get('actual_bytes',0) for r in res if r['status']=='PASS'),records=res)
    a.report.write_text(json.dumps(out,indent=2)+'\n')
    print('SUMMARY',summary,flush=True)
    return 0 if summary['PASS']==71 else 1

if __name__=='__main__': raise SystemExit(main())
