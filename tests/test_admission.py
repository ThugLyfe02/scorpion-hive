import asyncio
import threading
import unittest
from hive.admission import ResearchAdmission,ResearchBusy

class AdmissionTest(unittest.IsolatedAsyncioTestCase):
    async def test_cancelled_interaction_does_not_release_active_slot(self):
        pool=ResearchAdmission()
        self.addAsyncCleanup(pool.close)
        start=threading.Event();release=threading.Event()
        def work():
            start.set()
            return release.wait(3)
        f=pool.submit(work)
        try:
            self.assertTrue(await asyncio.to_thread(start.wait,1))
            f.cancel()
            with self.assertRaises(ResearchBusy):pool.submit(lambda:None)
            self.assertTrue(pool.snapshot()["busy"])
        finally:release.set()
        for _ in range(100):
            if not pool.busy:break
            await asyncio.sleep(.01)
        self.assertFalse(pool.busy)
        self.assertEqual(await pool.submit(lambda:42),42)
        await asyncio.sleep(0)
        self.assertEqual(pool.snapshot()["accepted"],2)
        self.assertEqual(pool.snapshot()["rejected"],1)

    async def test_failed_worker_releases_slot(self):
        pool=ResearchAdmission()
        self.addAsyncCleanup(pool.close)
        def fail():raise ValueError("fixture")
        with self.assertRaisesRegex(ValueError,"fixture"):await pool.submit(fail)
        for _ in range(100):
            if not pool.busy:break
            await asyncio.sleep(.01)
        self.assertEqual(await pool.submit(lambda:7),7)

    async def test_close_refuses_new_work(self):
        pool=ResearchAdmission()
        await pool.close()
        with self.assertRaises(ResearchBusy):pool.submit(lambda:None)
