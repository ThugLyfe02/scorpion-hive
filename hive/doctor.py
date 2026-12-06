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
    terminal=env.get("HIVE_TERMINAL_ENABLED","false").lower()=="true"
    launch=env.get("HIVE_LAUNCH_CHANNEL_ID","").strip()
    url=env.get("HIVE_TERMINAL_PUBLIC_URL","")
    checks["terminal_requires_community"]=not terminal or community
    checks["launch_channel_format"]=not launch or (community and snowflake(launch))
    if url:
        from hive.community.launch import terminal_url
        try:checks["terminal_public_url"]=bool(terminal_url(url)) and terminal
        except ValueError:checks["terminal_public_url"]=False
    if terminal:
        root=Path(env.get("HIVE_TERMINAL_ROOT","/app/terminal/dist"))
        checks["terminal_build_present"]=all((root/n).is_file() for n in ("index.html","app.js","style.css"))
        try:checks["terminal_port"]=1<=int(env.get("HIVE_TERMINAL_PORT","8080"))<=65535
        except ValueError:checks["terminal_port"]=False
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
