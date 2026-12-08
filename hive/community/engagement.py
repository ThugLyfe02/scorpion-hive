"""Aggregate, read-only participation evidence; no new tracking or identities.

A 10x improvement is an empirical target, not a software property. Compare
matched observation windows and eligible member cohorts after deployment.
"""
def engagement(store):
    with store.read_tx() as db:
        now=store.clock()
        # Use existing completion records. Exclude incomplete, cancelled, withdrawn.
        streams=(
          ("missions","SELECT actor,occurred FROM attempts"),
          ("expeditions","SELECT actor,earned FROM expedition_seals"),
          ("vault","SELECT actor,finished FROM vault_runs WHERE answer IS NOT NULL"),
          ("multiverse","SELECT actor,earned FROM multiverse_seals"),
          ("oracle","SELECT actor,finished FROM oracle_runs WHERE finished IS NOT NULL"),
          ("tribunal","SELECT actor,completed FROM tribunal_runs WHERE completed IS NOT NULL"),
          ("districts","SELECT actor,created FROM city_support"),
          ("olympiad","SELECT a.actor,e.closes FROM olympiad_answers a JOIN olympiad_events e ON e.code=a.event WHERE e.cancelled=0 GROUP BY a.event,a.actor HAVING COUNT(*)=6"),
          ("dispatches","SELECT actor,occurred FROM city_dispatches"),
          ("odyssey","SELECT actor,earned FROM odyssey_seals"),
          ("relay","SELECT actor,earned FROM relay_seals"),
          ("convergence","SELECT actor,earned FROM genesis_convergence"),
          ("civic_chapters","SELECT actor,earned FROM genesis_chapter_seals"),
          ("triad","SELECT actor,earned FROM referral_awards"),
          ("arcade_first_wins","SELECT actor,earned FROM arcade_records"),
          ("creator_play","SELECT a.actor,a.occurred FROM archive_attempts a JOIN archive_drafts d ON d.id=a.draft WHERE d.state='published' AND d.actor<>a.actor"),
        )
        rows=[];members=set();current=set();previous=set();counts=[0,0]
        for name,sql in streams:
            people=set();n=0
            for actor,t in db.execute(sql):
                if t is None or t>now:continue
                people.add(actor);members.add(actor);n+=1
                if now-7*86400<=t<=now:current.add(actor);counts[0]+=1
                elif now-14*86400<=t<now-7*86400:previous.add(actor);counts[1]+=1
            rows.append({"feature":name,"completions":n,"distinct_members":len(people)})
        # In a tiny community show only totals, not per-feature breakdowns.
        enrolled=db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        return {"enrolled":enrolled,"distinct_completers":len(members),
          "current_7d":{"members":len(current),"completions":counts[0]},
          "previous_7d":{"members":len(previous),"completions":counts[1]},
          "features":rows if enrolled>=5 else [],
          "qualification":"Current opt-in records only; rolling windows may differ in cohort and release exposure. No causal or 10x claim."}
