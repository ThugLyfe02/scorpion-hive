"""Offline checkpoint creation and isolated restore rehearsal.

Never replaces a live database. Stop the sole writer first. The SQLite backup API
copies committed data including WAL content. Two files are not a distributed
atomic snapshot; quiescing all writers is a mandatory operator precondition.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
from contextlib import closing

NAMES=("hive.sqlite3","community.sqlite3")
ID=re.compile(r"[a-zA-Z0-9_-]{1,64}")
LIMIT=2*1024**3

def digest(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size>LIMIT:
        raise ValueError("Missing, linked or oversized checkpoint file.")
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def integrity(path):
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)) as db:
        if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
            raise ValueError("SQLite integrity failure.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("Foreign-key integrity failure.")
        return sorted(r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'"))

def snapshot(source,dest):
    if not source.is_file() or source.is_symlink() or source.stat().st_size>LIMIT:
        raise ValueError("Source database missing or oversized.")
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro",uri=True,timeout=5)) as src:
        with closing(sqlite3.connect(dest,timeout=5)) as out:
            src.backup(out)
            out.execute("PRAGMA journal_mode=DELETE")
    dest.chmod(0o600)
    tables=integrity(dest)
    required={"missions","control"} if source.name=="hive.sqlite3" else {"profiles","attempts","questions"}
    if not required.issubset(tables):raise ValueError("Unexpected database schema.")
    return {"sha256":digest(dest),"bytes":dest.stat().st_size,"tables":tables}

def checkpoint(data,root,label,quiesced=False):
    if quiesced is not True:raise ValueError("Stop all HIVE writers before making a checkpoint.")
    if not isinstance(label,str) or not ID.fullmatch(label):raise ValueError("Invalid checkpoint label.")
    data,root=Path(data),Path(root)
    root.mkdir(mode=0o700,parents=True,exist_ok=True)
    target=root/label
    target.mkdir(mode=0o700) # exclusive; never overwrite a checkpoint
    try:
        files={n:snapshot(data/n,target/n) for n in NAMES}
        manifest={"version":1,"created_unix":int(time.time()),"files":files}
        p=target/"manifest.json"
        with p.open("x") as f:
            json.dump(manifest,f,sort_keys=True)
        p.chmod(0o600)
        for path in [target/n for n in NAMES]+[p]:
            with path.open("rb") as f:os.fsync(f.fileno())
        # Directory fsync supported on the Linux runtime; do not claim disk durability elsewhere.
        fd=os.open(target,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        fd=os.open(root,os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        return verify(target)
    except BaseException:
        shutil.rmtree(target)
        raise

def verify(target):
    target=Path(target)
    p=target/"manifest.json"
    if p.is_symlink() or not p.is_file() or p.stat().st_size>65536:raise ValueError("Missing or invalid manifest.")
    manifest=json.loads(p.read_text())
    if manifest.get("version")!=1 or set(manifest.get("files",{}))!=set(NAMES):
        raise ValueError("Unsupported checkpoint manifest.")
    for n,record in manifest["files"].items():
        f=target/n
        if digest(f)!=record["sha256"] or f.stat().st_size!=record["bytes"] or integrity(f)!=record["tables"]:
            raise ValueError("Checkpoint verification failed.")
    return manifest

def rehearse(checkpoint_path,destination):
    """Restore into a new isolated directory; revoke historical browser sessions."""
    source,dest=Path(checkpoint_path),Path(destination)
    manifest=verify(source)
    dest.mkdir(mode=0o700) # reject any existing path, including live data dir
    try:
        for n in NAMES:
            shutil.copyfile(source/n,dest/n)
            (dest/n).chmod(0o600)
            if digest(dest/n)!=manifest["files"][n]["sha256"]:
                raise ValueError("Copy digest mismatch.")
        with closing(sqlite3.connect(dest/"community.sqlite3")) as db,db:
            # A rehearsal must never resurrect a previously issued pairing/session token.
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='terminal_access'").fetchone():
                db.execute("DELETE FROM terminal_access")
        for n in NAMES:integrity(dest/n)
        return {"rehearsal":True,"production_replaced":False,"sessions_revoked":True,
            "warning":"Historical backups can contain erased member data. Reconcile erasures before any approved recovery."}
    except BaseException:
        shutil.rmtree(dest)
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    b=sub.add_parser("checkpoint")
    b.add_argument("--data",default="/data");b.add_argument("--root",default="/data/checkpoints")
    b.add_argument("--label",required=True);b.add_argument("--writers-stopped",action="store_true")
    v=sub.add_parser("verify");v.add_argument("path")
    r=sub.add_parser("rehearse");r.add_argument("path");r.add_argument("destination")
    a=p.parse_args()
    if a.command=="checkpoint":
        from .volume_lock import volume_lock
        with volume_lock(a.data):
            result=checkpoint(a.data,a.root,a.label,a.writers_stopped)
    elif a.command=="verify":result=verify(a.path)
    else:result=rehearse(a.path,a.destination)
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":main()
