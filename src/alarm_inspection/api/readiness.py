"""Bounded readiness checks, separate from process liveness."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from tempfile import TemporaryFile
from sqlalchemy import text
from fastapi.responses import JSONResponse
from alarm_inspection.api.common import UPLOAD_ROOT


class Readiness:
    def __init__(self, store, timeout=2):
        self.store, self.timeout = store, timeout
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='readiness')
        self.lock, self.pending = Lock(), None

    def check(self):
        with self.store() as session:
            session.execute(text('SELECT 1'))
        UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        with TemporaryFile(dir=UPLOAD_ROOT) as probe:
            probe.write(b'ready'); probe.flush()
        return {'status': 'ready'}

    def response(self):
        with self.lock:
            if self.pending is not None and not self.pending.done():
                return JSONResponse({'status': 'not_ready'}, status_code=503)
            self.pending = self.pool.submit(self.check)
            future = self.pending
        try:
            return JSONResponse(future.result(timeout=self.timeout))
        except Exception:
            # No database credentials or filesystem paths in the public endpoint.
            return JSONResponse({'status': 'not_ready'}, status_code=503)
