"""Strict comparison for a second run on the same software and CPU."""
from pathlib import Path
from hashlib import sha256
import sys,json
import pandas as pd
ROOT=Path(__file__).resolve().parent
def compare(other):
    assert ROOT!=other and (other/'audit/verification.json').exists()
    report={}
    for folder,pattern in [('forecasts','*.parquet'),('tables','*.csv'),('frozen','*.json')]:
        files=sorted(p.relative_to(ROOT) for p in (ROOT/folder).rglob(pattern))
        assert files and files==sorted(p.relative_to(other) for p in (other/folder).rglob(pattern))
        same=0
        for path in files:
            if (ROOT/path).read_bytes()==(other/path).read_bytes():
                same+=1
            else:
                assert path.name=='T14_convergence.csv',str(path)
                a,b=[pd.read_csv(r/path).drop(columns='wall_s') for r in [ROOT,other]]
                pd.testing.assert_frame_equal(a,b,check_exact=True)
        report[folder]=dict(files=len(files),byte_identical=same)
    for path in ['audit/verification.json','audit/quality.json','audit/T02_partitions.csv',
                 'audit/eligibility.csv.gz','audit/replay.json','audit/prefix.json']:
        assert (ROOT/path).read_bytes()==(other/path).read_bytes(),path
        report[path]=sha256((ROOT/path).read_bytes()).hexdigest()
    report.update(equal_excluding_wall_s=True,verification='pass')
    return report
if __name__=='__main__':print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2))
