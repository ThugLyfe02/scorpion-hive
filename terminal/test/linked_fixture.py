"""CI-only fixture using the real member API, never actual Discord credentials."""
import asyncio
import tempfile
from pathlib import Path
from hive.community.linked import Linked
from hive.community.terminal_api import start_terminal

async def main():
    with tempfile.TemporaryDirectory() as d:
        s=Linked(Path(d)/"db")
        s.enroll("a","initiate");s.enroll("b","forge")
        s.create_room("test-room","Qualification exercise",10)
        s.olympiad_publish("test-olympiad","Qualification Olympiad",15)
        # Two pre-existing contributors; the browser's first member becomes
        # the third after completing the Tribunal in this fixture.
        s.enroll("c","argus")
        for actor in ("b","c"):
            s.tribunal_open(actor,"echo-v1")
            for n,choice in enumerate((0,1,2)):s.tribunal_choose(actor,"echo-v1",n,choice)
            s.city_support(actor,"forum")
            s.metropolis_support(actor,"observatory")
        draft=s.archive_submit("b","The creator test","What is the probability of heads on a fair coin?",("0%","50%","100%"),1,"A fair coin has two equally likely outcomes.",True)
        for reviewer in ("founder-1","founder-2"):
            s.archive_review(reviewer,draft["id"],draft["digest"],"approve",{"founder-1","founder-2"})
        world=s.foundry_submit("b","The approved expedition","FOUNDRY-CI-01",True)
        for reviewer in ("founder-1","founder-2"):
            s.foundry_review(reviewer,world["id"],world["digest"],"approve",{"founder-1","founder-2"})
        custom=s.studio_submit("b","Approved custom map",{"version":"foundry-map-v1","walls":[45,46],"cores":[67,247],"exit":292},True)
        for reviewer in ("founder-1","founder-2"):
            s.studio_review(reviewer,custom["id"],custom["digest"],"approve",{"founder-1","founder-2"})
        # Seed the second graduate only; browser one earns all six checkpoints
        # and evaluates its own generated locks through real member API calls.
        with s.tx() as db:db.execute("INSERT INTO odyssey_seals VALUES(?,?,?)",("b","odyssey-v1",1))
        # Seed a historical award to isolate bonus browser rendering from referral qualification.
        with s.tx() as db:db.execute("INSERT INTO referral_awards VALUES(?,?)",("a",s.clock()))
        async def member(actor):return actor in ("a","b")
        runner=await start_terminal(s,Path("terminal/dist"),member,"127.0.0.1",0)
        try:
            port=runner.addresses[0][1]
            print(f"READY {port} {s.issue_pair('a')} {s.issue_pair('b')}",flush=True)
            await asyncio.Event().wait()
        finally:await runner.cleanup()
if __name__=="__main__":asyncio.run(main())
