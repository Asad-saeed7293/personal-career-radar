from __future__ import annotations

from app.models.discovery import Discovery
from app.models.mission import Mission
from app.services.llm.base import BriefingContent, MissionContent, RecapContent


class NullProvider:
    name = "template"

    def is_configured(self) -> bool:
        return True

    async def check_model(self) -> None:
        return None

    async def generate_briefing(self, discoveries: list[Discovery]) -> BriefingContent:
        top = sorted(discoveries, key=lambda d: d.relevance_score, reverse=True)[:5]
        releases = [d.title for d in top if d.category == "github_release"]
        repos = [d.title for d in top if d.category == "github_repo"]
        papers = [d.title for d in top if d.category == "research_paper"]

        if top:
            headline = top[0].title
            concept = top[0].category.replace("_", " ")
            mission_suggestion = f"Build a small implementation inspired by: {top[0].title}"
            resource = top[1].url if len(top) > 1 else None
        else:
            headline = "No major AI developments found yet — run a refresh to collect discoveries."
            concept = "AI engineering fundamentals"
            mission_suggestion = "Explore a foundational AI engineering concept."
            resource = None

        low_priority = [d.title for d in discoveries[5:8]]

        return BriefingContent(
            headline_summary=headline,
            model_releases=releases,
            repos_to_explore=repos,
            papers=papers,
            recommended_resource=resource,
            concept_to_study=concept,
            mission_suggestion=mission_suggestion,
            estimated_learning_time_minutes=120,
            low_priority_notes=low_priority,
        )

    async def generate_mission(self, discovery: Discovery | None, context: dict) -> MissionContent:
        title = discovery.title if discovery is not None else context.get("title", "Learning Mission")
        doc_links = [discovery.url] if discovery is not None else []

        return MissionContent(
            title=f"Implement: {title}",
            objective=f"Understand and practically implement the ideas behind '{title}'.",
            use_case=(
                "Apply this concept to a small BI/data analytics prototype, such as an insight assistant, "
                "documented data workflow, or evaluated model integration."
            ),
            prerequisites="Basic Python, familiarity with the relevant AI concept area.",
            required_tools=["Python", "pip"],
            plan_steps=[
                "Read the source material and note the core idea.",
                "Set up a minimal local environment.",
                "Implement a small working example.",
                "Write at least one test validating the example.",
                "Write a short summary of what was learned.",
            ],
            code_deliverables="A small runnable script or notebook demonstrating the concept.",
            tests_and_acceptance="At least one automated test passes against the implementation.",
            acceptance_criteria=[
                "Implementation runs without errors",
                "At least one test passes",
                "Summary notes are written",
            ],
            difficulty="medium",
            estimated_hours=3.0,
            documentation_links=doc_links,
            known_costs=None,
            portfolio_potential="Can be included as a small portfolio repo demonstrating applied AI engineering.",
        )

    async def generate_recap(self, mission: Mission) -> RecapContent:
        return RecapContent(
            concept_recap=f"You practiced: {mission.objective}",
            review_questions=[
                f"What problem does '{mission.title}' solve?",
                "What was the hardest part of the implementation?",
                "How would you extend this for production use?",
                "What tradeoffs did you make?",
                "What would you do differently next time?",
            ],
            variation_exercise="Repeat the mission using a different dataset or a different tool.",
            next_steps="Review this mission again in 7 and 30 days; pick a related, slightly harder mission next.",
        )
