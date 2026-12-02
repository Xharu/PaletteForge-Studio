"""Fail-fast admission for CPU and memory intensive API operations."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from math import ceil
import os
import re
from threading import Lock
from time import monotonic

from fastapi import Request

from app.api_errors import ApiError

BURST_UNITS = 24
UNITS_PER_SECOND = .5
BUSY_RESPONSES = {429: {"description": "Work budget exhausted"}, 503: {"description": "Worker occupied"}}


def cloud_mode() -> bool:
    return os.getenv("PALETTEFORGE_CLOUD_MODE", "").lower() == "true" or os.getenv("RENDER", "").lower() == "true"


def load_reference_token(required: bool) -> bytes | None:
    value = os.getenv("PALETTEFORGE_REFERENCE_TOKEN", "")
    if not value and not required:
        return None
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", value):
        raise RuntimeError("Configure PALETTEFORGE_REFERENCE_TOKEN with a 32–128 character URL-safe secret.")
    return value.encode("ascii")


class WorkAdmission:
    """One active action and, in cloud mode, a weighted process-local bucket."""

    def __init__(self, *, rate_limited: bool, clock: Callable[[], float] = monotonic):
        self._lock = Lock()
        self._busy = False
        self._rate_limited = rate_limited
        self._clock = clock
        self._updated = clock()
        self._units = float(BURST_UNITS)

    @contextmanager
    def claim(self, cost: int, *, reference: bool = False) -> Iterator[None]:
        with self._lock:
            if self._busy:
                raise ApiError(503, "REFERENCE_BUSY" if reference else "API_BUSY",
                               "El motor está ocupado. Inténtalo de nuevo.", headers={"Retry-After": "3"})
            if self._rate_limited:
                now = self._clock()
                self._units = min(BURST_UNITS, self._units + (now - self._updated) * UNITS_PER_SECOND)
                self._updated = now
                if self._units < cost:
                    retry = ceil((cost - self._units) / UNITS_PER_SECOND)
                    raise ApiError(429, "WORK_BUDGET_EXHAUSTED", "Se alcanzó el límite de trabajo temporal.",
                                   headers={"Retry-After": str(retry)})
                self._units -= cost
            self._busy = True
        try:
            yield
        finally:
            with self._lock:
                self._busy = False


async def catalogue_work(request: Request):
    route = request.scope["route"].path
    cost = 4 if route.endswith(("/palette.png", "/print.png", "/assets.zip")) else 2
    with request.app.state.admission.claim(cost):
        yield
