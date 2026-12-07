from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import TYPE_CHECKING

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.config import Settings, get_settings
from app.database import SessionLocal
from app.models.auth import User
from app.models.settings import SchedulerRun
from app.services.briefing_service import BriefingService
from app.services.discovery_service import run_discovery_refresh
from app.utils.timezone import KARACHI_TZ, now_utc

if TYPE_CHECKING:
    from app.services.collectors.base import Collector

logger = logging.getLogger("app.scheduler")

JOB_NAME = "daily_collection_and_briefing"


def _run_job_body(
    session_factory: Callable[[], Session],
    collectors: list[Collector] | None,
) -> None:
    db = session_factory()
    started_at = now_utc()
    status = "failed"
    detail: str | None = None
    try:
        asyncio.run(run_discovery_refresh(db, collectors=collectors))
        active_users = db.scalars(select(User).where(User.is_active.is_(True), User.setup_pending.is_(False))).all()
        for user in active_users:
            db.info["user_id"] = user.id
            asyncio.run(BriefingService(db).generate_for_today())
        status = "success"
    except Exception as exc:  # noqa: BLE001 - a bad run must never kill the scheduler process
        logger.exception("Scheduled job %s failed", JOB_NAME)
        detail = str(exc)
    finally:
        db.add(
            SchedulerRun(
                job_name=JOB_NAME,
                started_at=started_at,
                finished_at=now_utc(),
                status=status,
                detail=detail,
            )
        )
        db.commit()
        db.close()


class SchedulerService:
    def __init__(
        self,
        settings: Settings | None = None,
        session_factory: Callable[[], Session] | None = None,
        collectors: list[Collector] | None = None,
    ):
        self.settings = settings or get_settings()
        self.session_factory = session_factory or SessionLocal
        self.collectors = collectors
        self.scheduler = BackgroundScheduler(timezone=KARACHI_TZ)

    def _job(self) -> None:
        _run_job_body(self.session_factory, self.collectors)

    def start(self) -> None:
        self.scheduler.add_job(
            self._job,
            trigger=CronTrigger(
                hour=self.settings.scheduler_hour,
                minute=self.settings.scheduler_minute,
                timezone=KARACHI_TZ,
            ),
            id=JOB_NAME,
            max_instances=1,
            replace_existing=True,
        )
        self.scheduler.start()

    def shutdown(self) -> None:
        self.scheduler.shutdown(wait=False)

    def trigger_now(self) -> None:
        self._job()
