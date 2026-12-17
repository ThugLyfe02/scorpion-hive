"""Fixed research subprocess, bounded resource usage, no inherited credentials.

Not a sandbox for untrusted code. Only reviewed, compiled-in suites are allowed.
The parent owns all durable state and never gives the worker a database path.
"""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

SUITES=frozenset(("arena","stress","revision"))
MAX_OUTPUT=65536

def run_isolated(suite="arena",deadline=12):
    if suite not in SUITES or type(deadline) is not int or not 1<=deadline<=30:
        raise ValueError("Invalid fixed research request.")
    # Use the installed interpreter, fixed argv, explicit working directory.
    # Environment intentionally excludes tokens, proxies, user PATH and config.
    root=Path(__file__).resolve().parent.parent
    env={"PYTHONUNBUFFERED":"1","PYTHONDONTWRITEBYTECODE":"1","LANG":"C.UTF-8"}
    with tempfile.TemporaryFile() as out:
        try:
            p=subprocess.run([sys.executable,"-B","-m","hive.research_worker",suite],
                cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.DEVNULL,
                close_fds=True,timeout=deadline,check=False)
        except subprocess.TimeoutExpired:
            raise ValueError("Research worker exceeded wall-clock deadline.") from None
        if p.returncode!=0 or out.tell()>MAX_OUTPUT:
            raise ValueError("Research worker failed its execution contract.")
        out.seek(0)
        try:
            result=json.loads(out.read(MAX_OUTPUT+1))
            if not isinstance(result,dict) or result.get("promotion") is not False:
                raise ValueError("Invalid report.")
            from .community.qualification import canonical_digest
            canonical_digest(result)
            return result
        except (ValueError,TypeError):
            raise ValueError("Invalid research worker output.") from None

def main():
    if len(sys.argv)!=2 or sys.argv[1] not in SUITES:raise SystemExit(2)
    # Hard CPU and output caps in the trusted child. Container memory/pids caps
    # remain the outer limits; no claim of an independent security boundary.
    resource.setrlimit(resource.RLIMIT_CPU,(5,5))
    resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_OUTPUT,MAX_OUTPUT))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    if hasattr(os,"nice"):os.nice(10)
    if sys.argv[1]=="arena":
        from .arena import tournament
        report=tournament()
    elif sys.argv[1]=="stress":
        from .stress import stress_report
        report=stress_report()
    else:
        from .revision import revision_report
        report=revision_report()
    print(json.dumps(report,separators=(",",":"),allow_nan=False))

if __name__=="__main__":main()
