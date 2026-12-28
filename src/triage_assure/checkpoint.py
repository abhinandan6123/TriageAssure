"""Resumable job runner for time-limited sessions (Kaggle: 12 h hard limit; default stop at 11 h).

One pickle per finished job, written atomically. A rerun skips finished jobs. A
memory failure halves the worker count and retries only the unfinished jobs.
Load checkpoints only from your own runs: pickles can execute code.
"""
from __future__ import annotations
import hashlib, os, pickle, shutil, time
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

START = float(os.environ.setdefault("TA_START", str(time.time())))


class TimeUp(Exception):
    pass


def hours_left(limit_h: float) -> float:
    return limit_h - (time.time() - START) / 3600


class Store:
    def __init__(self, root, stage: str, resume_from=None):
        self.dir = Path(root) / stage; self.dir.mkdir(parents=True, exist_ok=True)
        if resume_from:
            for f in Path(resume_from).rglob(f"{stage}/*.pkl"):
                if not (self.dir / f.name).exists(): shutil.copy2(f, self.dir / f.name)

    def path(self, job): return self.dir / (hashlib.sha1(repr(job).encode()).hexdigest()[:20] + ".pkl")
    def done(self, job): return self.path(job).exists()

    def save(self, job, result):
        tmp = self.path(job).with_suffix(".tmp")
        with open(tmp, "wb") as f: pickle.dump((job, result), f, protocol=5)
        os.replace(tmp, self.path(job))

    def load(self, job):
        with open(self.path(job), "rb") as f: j, r = pickle.load(f)
        if j != job: raise ValueError("checkpoint does not match its job")
        return r


def run_jobs(fn, jobs, store: Store, workers: int, limit_h: float = 11.0, reserve_h: float = 0.15, log=print):
    """Results in job order. Raises TimeUp, with everything finished already saved."""
    todo = [j for j in jobs if not store.done(j)]
    log(f"{len(jobs) - len(todo)} of {len(jobs)} jobs already done; {len(todo)} to run on {workers} worker(s)")
    while todo:
        failed_memory = False; t0 = time.time(); n0 = len(todo)
        ex = ProcessPoolExecutor(workers); queue = iter(todo); live = {}
        def feed():
            for j in queue:
                live[ex.submit(fn, j)] = j; return True
            return False
        try:
            for _ in range(workers * 2): feed()
            n = 0
            while live:
                finished, _ = wait(live, return_when=FIRST_COMPLETED)
                for f in finished:
                    j = live.pop(f); store.save(j, f.result()); n += 1
                    if n % max(1, n0 // 20) == 0: log(f"  {n}/{n0} jobs, {time.time() - t0:.0f} s, {hours_left(limit_h):.2f} h left")
                    if hours_left(limit_h) > reserve_h: feed()
        except (MemoryError, BrokenProcessPool) as e:
            failed_memory = True; log(f"  worker lost ({type(e).__name__}); keeping finished jobs")
        finally:
            ex.shutdown(wait=True, cancel_futures=True)
        todo = [j for j in todo if not store.done(j)]
        if failed_memory:
            if workers == 1: raise MemoryError("one worker still runs out of memory; reduce the job size in configs/")
            workers = max(1, workers // 2); log(f"  retrying {len(todo)} jobs with {workers} worker(s)"); continue
        if todo: raise TimeUp(f"{len(todo)} jobs left; save this session's output and rerun with --resume-from")
    return [store.load(j) for j in jobs]
