"""Shared single-flight research admission across all founder command handlers.

A cancelled Discord interaction never releases a slot while the underlying
thread is still running. No queued executor backlog. Only gateway-loop use.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor

class ResearchBusy(ValueError):
    pass

class ResearchAdmission:
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="hive-research")
        self._busy=False
        self._closed=False
        self._accepted=0
        self._rejected=0
        self._completed=0

    @property
    def busy(self):return self._busy

    def submit(self,fn,*args):
        """Reserve synchronously on the event loop; return a shielded awaitable."""
        if self._closed or self._busy:
            self._rejected+=1
            raise ResearchBusy("Research capacity busy; retry after the active job completes.")
        loop=asyncio.get_running_loop()
        self._busy=True
        try:
            future=self.pool.submit(fn,*args)
        except BaseException:
            self._busy=False
            raise
        self._accepted+=1
        def done(_):
            # Worker completion, not Discord response cancellation, releases admission.
            try:loop.call_soon_threadsafe(self._release)
            except RuntimeError:pass # loop already closed; runtime is exiting
        future.add_done_callback(done)
        wrapped=asyncio.wrap_future(future,loop=loop)
        # Retrieve an exception even if the Discord handler was cancelled.
        # Awaiters still receive the same result/exception when connected.
        def observe(f):
            if not f.cancelled():f.exception()
        wrapped.add_done_callback(observe)
        return asyncio.shield(wrapped)

    def _release(self):
        self._completed+=1
        self._busy=False

    def snapshot(self):
        return {"busy":self._busy,"accepted":self._accepted,"rejected":self._rejected,
                "completed":self._completed,"capacity":1}

    async def close(self):
        self._closed=True
        await asyncio.to_thread(self.pool.shutdown,wait=True,cancel_futures=True)
