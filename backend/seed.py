"""Idempotent development seed: optional admin and fictitious catalog."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings
from .models import Device, Sensor, User
from .security import hash_password

logger = logging.getLogger(__name__)

DEMO_DEVICE_CODE = "DEV-DEMO-01"
DEMO_SENSORS = (
    ("SEN-FLOW-01", "Caudal de entrada", "flow", "m3/s"),
    ("SEN-PRESS-01", "Presión de tubería", "pressure", "bar"),
    ("SEN-LEVEL-01", "Nivel de embalse", "level", "m"),
)


def seed_initial_data(factory: sessionmaker, settings: Settings) -> None:
    db: Session = factory()
    try:
        if settings.seed_admin_username and settings.seed_admin_password:
            existing = db.scalar(
                select(User.id).where(User.username == settings.seed_admin_username)
            )
            if existing is None:
                db.add(
                    User(
                        username=settings.seed_admin_username,
                        password_hash=hash_password(settings.seed_admin_password),
                        display_name="Administrador local",
                        roles=["admin"],
                        is_active=True,
                    )
                )
                db.commit()
                logger.info("Seeded local administrator %s", settings.seed_admin_username)

        if settings.seed_demo_catalog:
            device = db.scalar(select(Device).where(Device.code == DEMO_DEVICE_CODE))
            if device is None:
                device = Device(
                    code=DEMO_DEVICE_CODE,
                    name="Central hidroeléctrica simulada",
                    description="Activo ficticio del prototipo académico; no es una instalación real.",
                    status="active",
                )
                db.add(device)
                db.flush()
            for code, name, measurement_type, unit in DEMO_SENSORS:
                exists = db.scalar(
                    select(Sensor.id).where(
                        Sensor.device_id == device.id, Sensor.code == code
                    )
                )
                if exists is None:
                    db.add(
                        Sensor(
                            device_id=device.id,
                            code=code,
                            name=name,
                            measurement_type=measurement_type,
                            unit=unit,
                            status="active",
                        )
                    )
            db.commit()
            logger.info("Seeded fictitious demo catalog")
    finally:
        db.close()
