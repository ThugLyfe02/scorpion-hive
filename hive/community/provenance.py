"""Read-only repository artifact validation. No writes or deployment claims."""
import json
import urllib.request
from .collective import REPO, Collective

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Redirect refused.")

def github_get(path,token=None):
    url="https://api.github.com/repos/"+REPO+"/"+path
    headers={"Accept":"application/vnd.github+json","User-Agent":"Scorpion-HIVE-Provenance"}
    if token:headers["Authorization"]="Bearer "+token
    req=urllib.request.Request(url,headers=headers)
    with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=10) as response:
        data=response.read(1048577)
    if len(data)>1048576:raise ValueError("Response too large.")
    return json.loads(data)

def verify_delivery(row,fetch):
    """Confirms existence, merge metadata and exact merge commit ancestry on main.

    Does not prove that the issue motivated the PR, that CI passed, or deployment.
    """
    if row.get("state") not in ("issue","pr","released"):raise ValueError("No linked engineering artifact.")
    issue=Collective._artifact(row["issue_url"],"issue").rsplit("/",1)[1]
    result={"issue_exists":False,"pr_exists":False,"merged_to_main":False,"commit_on_main":False}
    try:
        i=fetch("issues/"+issue)
        result["issue_exists"]=str(i.get("number"))==issue and "pull_request" not in i
        if row["state"] in ("pr","released"):
            pr=Collective._artifact(row["pr_url"],"pr").rsplit("/",1)[1]
            p=fetch("pulls/"+pr)
            result["pr_exists"]=str(p.get("number"))==pr and p.get("base",{}).get("repo",{}).get("full_name")==REPO
            result["merged_to_main"]=result["pr_exists"] and p.get("merged") is True and p.get("base",{}).get("ref")=="main"
            if row["state"]=="released":
                sha=Collective._artifact(row["release_url"],"released").rsplit("/",1)[1]
                if result["merged_to_main"] and p.get("merge_commit_sha")==sha:
                    c=fetch("compare/"+sha+"...main")
                    result["commit_on_main"]=c.get("status") in ("ahead","identical") and c.get("behind_by")==0 and c.get("base_commit",{}).get("sha")==sha
    except Exception:
        raise ValueError("GitHub verification unavailable or invalid; no verified claim made.") from None
    return result
