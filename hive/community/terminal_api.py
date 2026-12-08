"""Same-origin member-only HTTP interface; no operator endpoints.

Run behind HTTPS. Access logs disabled so credentials never appear in logs.
No cookies, CORS, query-string tokens or provider credentials in the browser.
"""
import asyncio
import hashlib
import time
from .live_world import LiveWorld
from .campus import install_campus
from pathlib import Path
from aiohttp import web

def app_for(store,static_root,check_member):
    app=web.Application(client_max_size=4096)
    gate=asyncio.Semaphore(8)
    live=LiveWorld()
    campus=install_campus(app,store,check_member)
    def observe_live():
        store._live_world_observation=(time.monotonic(),live.status())
    observe_live()
    root=Path(static_root).resolve()

    async def error(message,status):
        return web.json_response({"error":message},status=status,headers={"Cache-Control":"no-store"})

    @web.middleware
    async def security(request,handler):
        try:
            response=await handler(request)
        except web.HTTPException as exc:
            response=exc
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["Cache-Control"]="no-store"
        return response
    app.middlewares.append(security)
    # Limit expensive membership checks and reject unexpected action names before authentication.

    async def health(request):
        ready=all((root/name).is_file() for name in ("index.html","app.js","style.css"))
        return web.json_response({"ready":ready},status=200 if ready else 503)

    async def static(request):
        name={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[request.path]
        path=root/name
        if not path.is_file():return await error("Terminal build missing.",503)
        return web.FileResponse(path)

    async def handle(request):
        if gate.locked():return await error("Busy; retry later.",429)
        async with gate:
            try:
                if request.content_type!="application/json":return await error("JSON required.",415)
                body=await request.json()
                if not isinstance(body,dict):return await error("Invalid request.",400)
            except (ValueError,web.HTTPException):return await error("Invalid request.",400)
            action=request.match_info["action"]
            if action not in {"pair","passport","mission","answer","rooms","join","room","vote","atlas","events","progress","transfer","transfer-answer","lessons","lesson","lesson-answer","expedition-hub","expedition-create","expedition-join","expedition-start","expedition-status","expedition-reveal","expedition-vote","expedition-leave","vault-hub","vault-open","vault-inspect","vault-answer","constellation","multiverse-hub","multiverse-start","multiverse-status","multiverse-choice","multiverse-compare","multiverse-abandon","oracle-hub","oracle-open","oracle-answer","world-city","world-support","world-tribunal","world-hearing","world-hearing-choice","world-events","world-event-open","world-event-answer","world-event-visibility","world-event-results","world-archive","world-challenge","world-challenge-answer","world-discovery","world-dispatch","world-dispatch-answer","odyssey-hub","odyssey-claim","odyssey-open","odyssey-answer","relay-hub","relay-create","relay-join","relay-status","relay-reveal","relay-answer","relay-close","recovery-hub","recovery-open","recovery-answer","triad-status","triad-dossier","triad-answer","arcade-hub","arcade-start","arcade-status","arcade-move","arcade-abandon","live-create","live-join","live-snapshot","live-step","live-leave","foundry-hub","foundry-submit","foundry-withdraw","avatar","avatar-equip","metropolis","metropolis-support","metropolis-withdraw","studio-hub","studio-submit","studio-play","studio-withdraw","genesis-chapter","genesis-answer","logout"}:
                return await error("Unknown member action.",404)
            if action=="pair":
                try:
                    session=await asyncio.to_thread(store.exchange_pair,body.get("code"))
                    actor=await asyncio.to_thread(store.terminal_actor,session)
                    if not await check_member(actor):
                        await asyncio.to_thread(store.revoke_terminal,actor)
                        return await error("Scorpion guild membership required.",403)
                    return web.json_response({"session":session,"expires_in":1800})
                except ValueError:return await error("Invalid or expired pairing code.",401)
            auth=request.headers.get("Authorization","")
            if not auth.startswith("Bearer "):return await error("Pair in Discord first.",401)
            try:actor=await asyncio.to_thread(store.terminal_actor,auth[7:])
            except ValueError:return await error("Session expired or revoked.",401)
            binding=hashlib.sha256(auth[7:].encode()).hexdigest() if action.startswith("live-") else None
            if action.startswith("live-") and not live.admit(actor):
                observe_live()
                return await error("Shared world rate limit; retry shortly.",429)
            if not await check_member(actor):
                live.leave(actor)
                campus.leave(actor)
                observe_live()
                await asyncio.to_thread(store.revoke_terminal,actor)
                return await error("Scorpion guild membership required.",403)
            try:
                if action=="passport":
                    result={"passport":await asyncio.to_thread(store.passport,actor),"dna":await asyncio.to_thread(store.dna,actor)}
                elif action=="mission":
                    m=await asyncio.to_thread(store.next_mission,actor)
                    result={"mission":None if m is None else {"id":m.id,"title":m.title,"prompt":m.prompt,"choices":m.choices}}
                elif action=="answer":
                    result=await asyncio.to_thread(store.submit,actor,body.get("mission"),body.get("answer"))
                elif action=="rooms":
                    result={"rooms":await asyncio.to_thread(store.open_rooms)}
                elif action in ("join","room","vote"):
                    fn={"join":store.join_room,"room":store.room_status,"vote":store.vote_room}[action]
                    args=(actor,body.get("code"),body.get("answer")) if action=="vote" else (actor,body.get("code"))
                    if not isinstance(body.get("code"),str) or len(body["code"])>24:raise ValueError("Invalid room code.")
                    result=await asyncio.to_thread(fn,*args)
                elif action=="atlas":
                    result={"findings":await asyncio.to_thread(store.atlas)}
                elif action=="events":
                    result={"events":await asyncio.to_thread(store.founder_events)}
                elif action=="progress":
                    result={"progress":await asyncio.to_thread(store.community_progress)}
                elif action=="transfer":
                    result={"question":await asyncio.to_thread(store.transfer_next,actor)}
                elif action=="transfer-answer":
                    result=await asyncio.to_thread(store.transfer_answer,actor,body.get("question"),body.get("answer"))
                elif action=="lessons":
                    result={"lessons":await asyncio.to_thread(store.lessons,actor)}
                elif action in ("lesson","lesson-answer"):
                    lesson=body.get("lesson")
                    if type(lesson) is not int or not 1<=lesson<=2**31-1:raise ValueError("Invalid lesson.")
                    if action=="lesson":
                        result={"lesson":await asyncio.to_thread(store.play_lesson,actor,lesson)}
                    else:
                        result=await asyncio.to_thread(store.answer_lesson,actor,lesson,body.get("answer"))
                elif action=="expedition-hub":
                    result=await asyncio.to_thread(store.expedition_hub,actor)
                elif action=="expedition-create":
                    result=await asyncio.to_thread(store.expedition_create,actor,body.get("episode"))
                elif action in ("expedition-join","expedition-start","expedition-status","expedition-reveal","expedition-vote","expedition-leave"):
                    fn={"expedition-join":store.expedition_join,"expedition-start":store.expedition_start,
                        "expedition-status":store.expedition_status,"expedition-reveal":store.expedition_reveal,
                        "expedition-vote":store.expedition_vote,"expedition-leave":store.expedition_leave}[action]
                    code=body.get("code")
                    args=[actor,code]
                    if action in ("expedition-reveal","expedition-vote"):args.append(body.get("chapter"))
                    if action=="expedition-vote":args.append(body.get("answer"))
                    if action=="expedition-leave" and body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result=await asyncio.to_thread(fn,*args)
                elif action=="vault-hub":
                    result={"dossiers":await asyncio.to_thread(store.vault_hub,actor)}
                elif action=="constellation":
                    result=await asyncio.to_thread(store.constellation,actor)
                elif action in ("vault-open","vault-inspect","vault-answer"):
                    fn={"vault-open":store.vault_open,"vault-inspect":store.vault_inspect,"vault-answer":store.vault_answer}[action]
                    args=[actor,body.get("dossier")]
                    if action=="vault-inspect":args.append(body.get("exhibit"))
                    if action=="vault-answer":args.append(body.get("answer"))
                    result=await asyncio.to_thread(fn,*args)
                elif action=="multiverse-hub":
                    result=await asyncio.to_thread(store.multiverse_hub,actor)
                elif action=="multiverse-start":
                    result=await asyncio.to_thread(store.multiverse_start,actor,body.get("world"))
                elif action=="multiverse-status":
                    result=await asyncio.to_thread(store.multiverse_status,actor,body.get("run"))
                elif action=="multiverse-choice":
                    result=await asyncio.to_thread(store.multiverse_choose,actor,body.get("run"),body.get("stage"),body.get("choice"))
                elif action=="multiverse-compare":
                    result=await asyncio.to_thread(store.multiverse_compare,actor,body.get("first"),body.get("second"))
                elif action=="multiverse-abandon":
                    if body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result=await asyncio.to_thread(store.multiverse_abandon,actor,body.get("run"))
                elif action=="oracle-hub":
                    result={"trials":await asyncio.to_thread(store.oracle_hub,actor)}
                elif action=="oracle-open":
                    result=await asyncio.to_thread(store.oracle_open,actor,body.get("trial"))
                elif action=="oracle-answer":
                    result=await asyncio.to_thread(store.oracle_answer,actor,body.get("trial"),body.get("stage"),body.get("probability"))
                elif action=="world-city":
                    result=await asyncio.to_thread(store.civilization,actor)
                elif action=="world-support":
                    result=await asyncio.to_thread(store.city_support,actor,body.get("district"))
                elif action=="world-tribunal":
                    result={"hearings":await asyncio.to_thread(store.tribunal_hub,actor)}
                elif action=="world-hearing":
                    result=await asyncio.to_thread(store.tribunal_open,actor,body.get("case"))
                elif action=="world-hearing-choice":
                    result=await asyncio.to_thread(store.tribunal_choose,actor,body.get("case"),body.get("stage"),body.get("choice"))
                elif action=="world-events":
                    result={"events":await asyncio.to_thread(store.olympiad_hub,actor)}
                elif action=="world-event-open":
                    result=await asyncio.to_thread(store.olympiad_join,actor,body.get("code"))
                elif action=="world-event-answer":
                    result=await asyncio.to_thread(store.olympiad_answer,actor,body.get("code"),body.get("stage"),body.get("choice"))
                elif action=="world-event-visibility":
                    await asyncio.to_thread(store.olympiad_visibility,actor,body.get("code"),body.get("visible"))
                    result=await asyncio.to_thread(store.olympiad_status,actor,body.get("code"))
                elif action=="world-event-results":
                    result=await asyncio.to_thread(store.olympiad_results,actor,body.get("code"))
                elif action=="world-archive":
                    result=await asyncio.to_thread(store.archive_hub,actor)
                elif action=="world-challenge":
                    result=await asyncio.to_thread(store.archive_play,actor,body.get("id"))
                elif action=="world-challenge-answer":
                    result=await asyncio.to_thread(store.archive_answer,actor,body.get("id"),body.get("answer"))
                elif action=="world-discovery":
                    result=await asyncio.to_thread(store.collective_discovery,actor)
                elif action=="world-dispatch":
                    result=await asyncio.to_thread(store.city_dispatch,actor,body.get("district"))
                elif action=="world-dispatch-answer":
                    result=await asyncio.to_thread(store.city_dispatch_answer,actor,body.get("district"),body.get("choice"))
                elif action=="odyssey-hub":
                    result=await asyncio.to_thread(store.odyssey,actor)
                elif action=="odyssey-claim":
                    result=await asyncio.to_thread(store.odyssey_claim,actor,body.get("chapter"))
                elif action=="odyssey-open":
                    result=await asyncio.to_thread(store.odyssey_open,actor,body.get("kind"))
                elif action=="odyssey-answer":
                    result=await asyncio.to_thread(store.odyssey_answer,actor,body.get("kind"),body.get("answer"))
                elif action=="relay-hub":
                    result=await asyncio.to_thread(store.relay_hub,actor)
                elif action=="relay-create":
                    result=await asyncio.to_thread(store.relay_create,actor)
                elif action in ("relay-join","relay-status","relay-reveal","relay-answer","relay-close"):
                    fn={"relay-join":store.relay_join,"relay-status":store.relay_status,"relay-reveal":store.relay_reveal,
                        "relay-answer":store.relay_answer,"relay-close":store.relay_close}[action]
                    args=[actor,body.get("code")]
                    if action in ("relay-reveal","relay-answer"):args.append(body.get("stage"))
                    if action=="relay-answer":args.append(body.get("answer"))
                    if action=="relay-close" and body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result=await asyncio.to_thread(fn,*args)
                elif action=="recovery-hub":
                    result=await asyncio.to_thread(store.odyssey_recovery,actor)
                elif action=="recovery-open":
                    result=await asyncio.to_thread(store.recovery_open,actor,body.get("kind"))
                elif action=="recovery-answer":
                    result=await asyncio.to_thread(store.recovery_answer,actor,body.get("kind"),body.get("answer"))
                elif action=="triad-status":
                    result=await asyncio.to_thread(store.referral_status,actor)
                elif action=="triad-dossier":
                    result=await asyncio.to_thread(store.referral_bonus,actor)
                elif action=="triad-answer":
                    result=await asyncio.to_thread(store.referral_bonus_answer,actor,body.get("stage"),body.get("choice"))
                elif action=="arcade-hub":
                    result=await asyncio.to_thread(store.arcade_hub,actor)
                elif action=="arcade-start":
                    result=await asyncio.to_thread(store.arcade_start,actor,body.get("game"))
                elif action=="arcade-status":
                    result=await asyncio.to_thread(store.arcade_status,actor,body.get("run"))
                elif action=="arcade-move":
                    result=await asyncio.to_thread(store.arcade_move,actor,body.get("run"),body.get("revision"),body.get("move"))
                elif action=="arcade-abandon":
                    if body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result=await asyncio.to_thread(store.arcade_abandon,actor,body.get("run"),body.get("revision"))
                elif action=="live-create":
                    result=live.create(actor,binding,body.get("consent"),body.get("mode","twin"))
                elif action=="live-join":
                    result=live.join(actor,binding,body.get("code"),body.get("consent"))
                elif action=="live-snapshot":
                    result=live.snapshot(actor,binding,body.get("code"))
                elif action=="live-step":
                    result=live.step(actor,binding,body.get("code"),body.get("revision"),body.get("move"))
                elif action=="live-leave":
                    live.leave(actor,binding);result={"left":True}
                elif action=="foundry-hub":
                    result=await asyncio.to_thread(store.foundry_hub,actor)
                elif action=="foundry-submit":
                    result=await asyncio.to_thread(store.foundry_submit,actor,body.get("title"),body.get("seed"),body.get("consent"))
                elif action=="foundry-withdraw":
                    if body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result={"withdrawn":await asyncio.to_thread(store.foundry_withdraw,actor,body.get("id"))}
                elif action=="avatar":
                    result=await asyncio.to_thread(store.avatar,actor)
                elif action=="avatar-equip":
                    result=await asyncio.to_thread(store.avatar_equip,actor,body.get("revision"),body.get("suit"),body.get("armor"),body.get("aura"))
                elif action=="metropolis":
                    result=await asyncio.to_thread(store.metropolis,actor)
                elif action=="metropolis-support":
                    result=await asyncio.to_thread(store.metropolis_support,actor,body.get("district"))
                elif action=="metropolis-withdraw":
                    if body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result=await asyncio.to_thread(store.metropolis_withdraw,actor,body.get("district"))
                elif action=="studio-hub":
                    result=await asyncio.to_thread(store.studio_hub,actor)
                elif action=="studio-submit":
                    result=await asyncio.to_thread(store.studio_submit,actor,body.get("title"),body.get("map"),body.get("consent"))
                elif action=="studio-play":
                    result=await asyncio.to_thread(store.studio_play,actor,body.get("id"))
                elif action=="studio-withdraw":
                    if body.get("confirm") is not True:raise ValueError("Explicit confirmation required.")
                    result={"withdrawn":await asyncio.to_thread(store.studio_withdraw,actor,body.get("id"))}
                elif action=="genesis-chapter":
                    result=await asyncio.to_thread(store.genesis_chapter,actor,body.get("chapter"))
                elif action=="genesis-answer":
                    result=await asyncio.to_thread(store.genesis_answer,actor,body.get("chapter"),body.get("stage"),body.get("choice"))
                elif action=="logout":
                    live.leave(actor)
                    campus.leave(actor)

                    await asyncio.to_thread(store.revoke_terminal,actor)
                    result={"revoked":True}
                else:return await error("Unknown member action.",404)
            except (ValueError,TypeError):return await error("Action unavailable or invalid. Refresh and try again.",400)
            finally:
                if action.startswith("live-") or action=="logout":observe_live()
            return web.json_response(result)
    for path in ("/","/app.js","/style.css"):app.router.add_get(path,static)
    app.router.add_get("/healthz",health)
    app.router.add_post("/api/{action}",handle)
    return app

async def start_terminal(store,static_root,check_member,host,port):
    runner=web.AppRunner(app_for(store,static_root,check_member),access_log=None)
    await runner.setup()
    try:await web.TCPSite(runner,host,port).start()
    except BaseException:
        await runner.cleanup();raise
    return runner
