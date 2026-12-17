"""Cooperative single-writer host lock for Linux Docker and macOS.

All gateways and offline checkpoint commands must use the same volume and
lock path. Kernel releases the lock on process death. Never unlink the file.
This is not a distributed lock or protection against non-cooperating writers.
"""
import fcntl
import os
from pathlib import Path
from contextlib import contextmanager

@contextmanager
def volume_lock(directory):
    root=Path(directory).resolve()
    path=root/".hive-writer.lock"
    fd=os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError("HIVE data volume is already locked. Stop the existing gateway before maintenance.") from None
        yield
    finally:os.close(fd)
