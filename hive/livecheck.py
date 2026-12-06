"""Explicit, read-only Discord REST smoke check. Run on the secret-owning host.

No Discord messages, writes, token display, or network calls without invocation.
"""
import json
import os
import re
import urllib.request

APP="1578104245343752202"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Unexpected redirect.")

def discord_get(token,path):
    req=urllib.request.Request("https://discord.com/api/v10/"+path,
        headers={"Authorization":"Bot "+token,"User-Agent":"DiscordBot (https://github.com/ThugLyfe02/scorpion-hive, 0.5)"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    with opener.open(req,timeout=10) as res:data=res.read(1048577)
    if len(data)>1048576:raise ValueError("Response too large.")
    return json.loads(data)

def check(env,fetch):
    gid=env.get("DISCORD_GUILD_ID","")
    operators=env.get("HIVE_OPERATOR_IDS","").split(",")
    channel=env.get("HIVE_LAUNCH_CHANNEL_ID","")
    if not re.fullmatch(r"\d{17,20}",gid) or not all(re.fullmatch(r"\d{17,20}",x.strip()) for x in operators):
        return {"configuration":False}
    if channel and not re.fullmatch(r"\d{17,20}",channel):return {"configuration":False}
    result={}
    def probe(name,path,predicate):
        try:result[name]=bool(predicate(fetch(path)))
        except Exception:result[name]=False
    probe("correct_bot_application","users/@me",lambda d:d.get("id")==APP and d.get("bot") is True)
    if not result["correct_bot_application"]:return result
    probe("configured_guild_access","guilds/"+gid,lambda d:d.get("id")==gid)
    for n,operator in enumerate(operators,1):
        probe("operator_"+str(n)+"_is_member","guilds/"+gid+"/members/"+operator.strip(),
            lambda d:d.get("user",{}).get("id")==operator.strip() and not d.get("user",{}).get("bot",False))
    expected={"hive-status","hive-propose","hive-cancel","hive-pause"}
    if env.get("HIVE_COMMUNITY_ENABLED","false").lower()=="true":
        expected|={"nexus","mission","passport","war-rooms","terminal-link","intelligence-dna","nemesis-prime","genesis-atlas"}
        if channel:expected.add("hive-launch-panel")
    probe("required_guild_commands","applications/"+APP+"/guilds/"+gid+"/commands",
          lambda d:isinstance(d,list) and expected<={c.get("name") for c in d})
    if channel:probe("launch_channel_in_guild","channels/"+channel,lambda d:d.get("guild_id")==gid and d.get("type") in (0,5))
    return result

def main():
    token=os.environ.get("DISCORD_BOT_TOKEN","")
    if not token:
        print("BLOCKED discord_token_present");return 1
    results=check(os.environ,lambda path:discord_get(token,path))
    for name,passed in results.items():print(("PASS " if passed else "BLOCKED ")+name)
    print("Read-only REST check; live button interactions and Discord Activity still require manual verification.")
    return 0 if results and all(results.values()) else 1

if __name__=="__main__":raise SystemExit(main())
