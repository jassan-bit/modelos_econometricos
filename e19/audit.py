"""Run after publication. Optional runtime measurement and formula cross-check."""
from time import perf_counter
from pathlib import Path
import tempfile
import json
import sys
from e19.run import OUT, compute, verify
from e19.plot import render
from e19.check_formula import verify as formula


def audit():
    start=perf_counter()
    verify()
    elapsed=perf_counter()-start
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        start=perf_counter()
        compute(out)
        render(out)
        run_time=perf_counter()-start
        assert {p.name for p in OUT.iterdir()}=={p.name for p in out.iterdir()}
        bad=[f.name for f in OUT.iterdir() if (out/f.name).read_bytes()!=f.read_bytes()]
        if bad: raise AssertionError('Differing bytes: '+str(bad))
    return dict(python=sys.version.split()[0],mode='archived inputs, Linux, one process',
                verification_and_cv_seconds=elapsed,full_run_including_cv_plot_and_audit_seconds=run_time,
                identical_files=len(list(OUT.iterdir())),formula=formula())


if __name__=='__main__':
    print(json.dumps(audit(),indent=2),file=sys.stderr)
