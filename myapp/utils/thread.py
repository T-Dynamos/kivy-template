import os
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import cpu_count

from ..loggable import Loggable
from .ui_utils import next_frame

try:
    MAX_WORKERS = len(os.sched_getaffinity(0)) * 2
except Exception:
    MAX_WORKERS = cpu_count() * 2

MAX_WORKERS = max(8, MAX_WORKERS)


class BGThread(Loggable):
    def __init__(self):
        self._thread = ThreadPoolExecutor(MAX_WORKERS)
        self._running_tasks: dict[int, str] = {}

    def _function_wrapper(self, function_, fname, args, kwargs, on_complete):
        tid = threading.get_ident()
        self._running_tasks[tid] = fname
        start = time.time()
        output = None
        try:
            output = function_(*args, **kwargs)
        except Exception:
            self._log(traceback.format_exc().strip(), mode="error")
        finally:
            duration = time.time() - start
            if duration > 5.0:
                self._log(f"{fname} ran for {duration:.2f}s", mode="warning")
            self._running_tasks.pop(tid, None)
        if on_complete is not None:
            next_frame(on_complete, output)

    def submit(self, function_, *args, on_complete=None, **kwargs):
        fname = getattr(function_, "__name__", str(function_))
        self._thread.submit(
            self._function_wrapper,
            function_,
            fname,
            args,
            kwargs,
            on_complete,
        )

    def shutdown(self):
        self._thread.shutdown(wait=False, cancel_futures=True)


bg_thread = BGThread()
