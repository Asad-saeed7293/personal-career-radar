from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.models.settings import SchedulerRun
from app.services.collectors.base import RawDiscovery
from app.services.scheduler_service import JOB_NAME, SchedulerService


class _EmptyCollector:
    slug = "github"

    async def collect(self, client):
        return [RawDiscovery(title="x", url="https://example.com/x", source_slug="github", category="github_repo")]


def test_scheduler_registers_single_job_at_configured_karachi_time():
    settings = Settings(scheduler_hour=9, scheduler_minute=30)
    service = SchedulerService(settings=settings)
    service.start()
    try:
        jobs = service.scheduler.get_jobs()
        assert len(jobs) == 1
        job = jobs[0]
        assert job.id == JOB_NAME
        fields = {field.name: str(field) for field in job.trigger.fields}
        assert fields["hour"] == "9"
        assert fields["minute"] == "30"
        assert str(job.trigger.timezone) == "Asia/Karachi"
    finally:
        service.shutdown()


def test_duplicate_overlapping_trigger_is_prevented_by_max_instances():
    service = SchedulerService()
    service.start()
    try:
        job = service.scheduler.get_job(JOB_NAME)
        assert job.max_instances == 1
    finally:
        service.shutdown()


def test_trigger_now_records_scheduler_run_row(db_session):
    factory = sessionmaker(bind=db_session.get_bind())
    service = SchedulerService(session_factory=factory, collectors=[_EmptyCollector()])

    service.trigger_now()

    runs = db_session.query(SchedulerRun).all()
    assert len(runs) == 1
    assert runs[0].job_name == JOB_NAME
    assert runs[0].status == "success"
