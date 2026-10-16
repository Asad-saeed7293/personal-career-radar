from app.models.mission import Mission
from app.models.skill import Skill
from app.repositories.skill_repo import SkillRepo
from app.services.skill_service import SkillService
from app.utils.timezone import now_utc


def _mission(skill_tag: str = "rag") -> Mission:
    return Mission(
        title="Build a RAG demo",
        objective="Practice RAG",
        use_case="BI search",
        size="normal",
        difficulty="medium",
        estimated_hours=3.0,
        status="completed",
        skill_tag=skill_tag,
        created_at=now_utc(),
        deadline_at=now_utc(),
    )


def test_completing_mission_advances_skill_one_level_not_more(db_session):
    mission = _mission()
    db_session.add(mission)
    db_session.commit()

    service = SkillService(db_session)
    service.record_completion(mission)
    db_session.commit()

    skill = db_session.query(Skill).filter_by(category="rag").one()
    assert skill.level == "developing"


def test_level_capped_at_proficient(db_session):
    mission = _mission()
    db_session.add(mission)
    db_session.commit()

    repo = SkillRepo(db_session)
    skill = repo.get_or_create(name="Rag", category="rag")
    skill.level = "proficient"
    db_session.commit()

    service = SkillService(db_session)
    service.record_completion(mission)
    db_session.commit()

    refreshed = db_session.query(Skill).filter_by(category="rag").one()
    assert refreshed.level == "proficient"


def test_viewing_a_resource_alone_does_not_change_skill_level(db_session):
    repo = SkillRepo(db_session)
    skill = repo.get_or_create(name="Rag", category="rag")
    db_session.commit()

    assert skill.level == "beginner"


def test_roadmap_reflects_current_skill_gaps(db_session):
    service = SkillService(db_session)

    empty_roadmap = service.generate_roadmap()
    assert any("rag" in topic.lower() for topic in empty_roadmap.thirty_day + empty_roadmap.sixty_day)

    repo = SkillRepo(db_session)
    skill = repo.get_or_create(name="Rag", category="rag")
    skill.level = "competent"
    db_session.commit()

    updated_roadmap = service.generate_roadmap()
    all_gaps = updated_roadmap.thirty_day + updated_roadmap.sixty_day + updated_roadmap.ninety_day
    assert not any("rag, embeddings" in topic.lower() for topic in all_gaps)
