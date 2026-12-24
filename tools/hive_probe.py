"""Offline HIVE read isolation attribution, invoked outside the application."""
import os
import json
from contextlib import contextmanager
from threading import Lock
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch


def profile(root):
    sys.path.insert(0,str(root.resolve()))
    from hive.benchmarks import run_case,p95,Research
    import hive.benchmarks as bench
    class Serialized(Research):
        def __init__(self,*a,**kw):
            self.writer = Lock()
            super().__init__(*a,**kw)

        @contextmanager
        def tx(self):
            if not self.writer.acquire(timeout=5):
                raise TimeoutError('writer timeout')
            try:
                with super().tx() as db:
                    yield db
            finally:
                self.writer.release()
    modes = ['snapshot','legacy','serialized']
    if (root/'hive/community/admission.py').exists():
        modes.append('adaptive')
    original = sqlite3.connect
    data = []
    with tempfile.TemporaryDirectory() as tmp:
        for rep in range(4):
            for busy in (False,True):
                for mode in modes[rep:]+modes[:rep]:
                    legacy = mode=='legacy' 
                    file = Path(tmp)/f'{rep}-{busy}-{mode}.db'
                    waits = []
                    class Meter(sqlite3.Connection):
                        def execute(self,sql,*args,**kwargs):
                            if sql.strip().upper()!='BEGIN IMMEDIATE':
                                return super().execute(sql,*args,**kwargs)
                            start = time.perf_counter_ns()
                            result = super().execute(sql,*args,**kwargs)
                            waits.append((time.perf_counter_ns()-start)/1e6)
                            return result
                    def connect(path,*args,**kwargs):
                        if str(path)==str(file):
                            kwargs['factory'] = Meter
                        return original(path,*args,**kwargs)
                    with patch.dict(os.environ,{'HIVE_WRITE_ADMISSION':'adaptive' if mode=='adaptive' else 'baseline'}), patch.object(sqlite3,'connect',connect), patch.object(bench,'Research',Serialized if mode=='serialized' else Research):
                        result = run_case(file,64,4,busy,legacy)
                    if not result['contract_passed'] or result['duplicate_xp']:
                        raise ValueError('HIVE integrity')
                    # Last transaction verifies attempts. Exclude enrollment and setup.
                    count = 64*(3 if legacy else 2)
                    sample = waits[-count-1:-1]
                    if len(sample)!=count:
                        raise ValueError('unexpected writer sample')
                    data.append(dict(busy=busy,mode=mode,
                        p95_ms=result['journey_p95_ms'],throughput=result['journeys_per_second'],
                        lock_p95_ms=round(p95(sample),4),lock_max_ms=round(max(sample),4),
                        waits_over_10ms=sum(v>10 for v in sample)))
    out={}
    for busy in (False,True):
        for mode in modes:
            rows=[r for r in data if r['busy']==busy and r['mode']==mode]
            key=('busy' if busy else 'quiet')+'_'+mode
            out[key]={k:round(statistics.median(r[k] for r in rows),4)
                      for k in rows[0] if k not in ('mode','busy')}
    return {'medians':out,'cases':data}


if __name__=='__main__':
    result=profile(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2))
    print(json.dumps(result['medians']))
