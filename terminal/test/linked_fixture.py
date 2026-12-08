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
        async def member(actor):return actor in ("a","b")
        runner=await start_terminal(s,Path("terminal/dist"),member,"127.0.0.1",0)
        try:
            port=runner.addresses[0][1]
            print(f"READY {port} {s.issue_pair('a')} {s.issue_pair('b')}",flush=True)
            await asyncio.Event().wait()
        finally:await runner.cleanup()
if __name__=="__main__":asyncio.run(main())
