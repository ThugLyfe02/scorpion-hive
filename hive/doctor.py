"""Offline deployment preflight; never prints credentials or makes external calls."""
import os
import re
import sqlite3
from pathlib import Path

def report(env):
    def present(key):return bool(env.get(key,"").strip())
    def snowflake(v):return bool(re.fullmatch(r"[0-9]{17,20}",v))
    operators=[x.strip() for x in env.get("HIVE_OPERATOR_IDS","").split(",") if x.strip()]
    community=env.get("HIVE_COMMUNITY_ENABLED","false").lower()=="true"
    grok=env.get("HIVE_GROK_ENABLED","false").lower()=="true"
    try:quota=1<=int(env.get("HIVE_GROK_DAILY_REQUESTS","20"))<=100
    except ValueError:quota=False
    checks={"discord_token_present":present("DISCORD_BOT_TOKEN"),
            "guild_id_format":snowflake(env.get("DISCORD_GUILD_ID","")),
            "operator_ids_format":bool(operators) and all(snowflake(x) for x in operators),
            "grok_requires_community":not grok or community,
            "grok_configuration":not grok or (present("XAI_API_KEY") and bool(re.fullmatch(r"grok-[a-zA-Z0-9.-]{1,80}",env.get("HIVE_GROK_MODEL",""))) and quota)}
    path=Path(env.get("HIVE_DB_PATH","hive.sqlite3"))
    checks["data_directory_writable"]=path.parent.is_dir() and os.access(path.parent,os.W_OK)
    for dbpath in (path,path.with_name("community.sqlite3")):
        if dbpath.exists():
            try:
                with sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro",uri=True,timeout=3) as db:
                    checks[dbpath.name+"_integrity"]=db.execute("PRAGMA quick_check").fetchone()[0]=="ok"
            except (sqlite3.Error,OSError):checks[dbpath.name+"_integrity"]=False
    return checks

def main():
    checks=report(os.environ)
    for k,v in checks.items():print(f"{'PASS' if v else 'BLOCKED'} {k}")
    print("Offline preflight only: no authentication, API call or live guild verification performed.")
    return 0 if all(checks.values()) else 1

if __name__=="__main__":raise SystemExit(main())
