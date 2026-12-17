"""Independent Python fixture generator for browser/server map contract parity."""
import json
import random
from .community.studio_publication import qualify_map,interior,START,VERSION,COLS,ROWS

def cases():
    rng=random.Random(20261208)
    space=[n for n in range(COLS*ROWS) if interior(n) and n!=START]
    out=[]
    for i in range(128):
        cells=rng.sample(space,8+i%64)
        n=1+i%6
        m={"version":VERSION,"walls":cells[n+1:],"cores":cells[:n],"exit":cells[n]}
        variants=(("base",m),("reordered",{**m,"walls":list(reversed(m["walls"])),"cores":list(reversed(m["cores"]))}),
                  ("overlap",{**m,"walls":[*m["walls"],m["exit"]]}),
                  ("wrong_version" if i%2==0 else "boolean_tile",
                   {**m,"version":"unknown"} if i%2==0 else {**m,"cores":[True]}))
        for kind,v in variants:
            try:normalized,q=qualify_map(v);expected={"accepted":True,"map":normalized,"qualification":q}
            except ValueError:expected={"accepted":False}
            out.append({"id":f"{i}-{kind}","map":v,"expected":expected})
    return out
if __name__=="__main__":print(json.dumps(cases(),separators=(",",":")))
