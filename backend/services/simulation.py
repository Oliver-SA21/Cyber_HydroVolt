"""Local fictitious telemetry generator."""

from __future__ import annotations

import asyncio
import math
import random
import uuid
from datetime import datetime, timezone

from sqlalchemy import select

from ..config import Settings
from ..models import Sensor
from ..schemas import MeasurementBatch, MeasurementInput
from .telemetry import ingest_measurements


class SimulationRunner:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self._run_id = str(uuid.uuid4())

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def start(
        self,
        app,
        interval_ms: int,
        scenario_id: uuid.UUID | None,
    ) -> None:
        if self.running:
            return
        self._stop = asyncio.Event()
        self._run_id = str(uuid.uuid4())
        self._task = asyncio.create_task(
            self._loop(app, interval_ms, scenario_id), name="chv-simulation"
        )

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None

    async def _loop(self, app, interval_ms: int, scenario_id: uuid.UUID | None) -> None:
        settings: Settings = app.state.settings
        factory = app.state.session_factory
        counter = 0
        while not self._stop.is_set():
            counter += 1
            try:
                with factory() as db:
                    sensors = list(
                        db.scalars(select(Sensor).where(Sensor.status == "active"))
                    )
                    if sensors:
                        measurements = []
                        for index, sensor in enumerate(sensors):
                            value = 50.0 + 5.0 * math.sin(counter / 10.0 + index) + random.uniform(-0.4, 0.4)
                            measurements.append(
                                MeasurementInput(
                                    sensor_id=sensor.id,
                                    observed_at=datetime.now(timezone.utc),
                                    value=round(value, 6),
                                    unit=sensor.unit,
                                    source_id=f"sim:{self._run_id}:{counter}:{sensor.id}",
                                    sequence=counter,
                                )
                            )
                        ingest_measurements(
                            db, MeasurementBatch(measurements=measurements), settings
                        )
            except Exception:
                # A transient failure must not kill the simulation task.
                pass
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=interval_ms / 1000.0)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                raise
