import asyncio

from personal_agent import hermes_tasks, onboarding, projects

ECC_SKILLS = {
    "tdd-workflow", "verification-loop", "coding-standards", "search-first", "git-workflow",
    "security-review", "error-handling", "python-patterns", "python-testing",
    "api-design", "backend-patterns", "postgres-patterns", "database-migrations",
}


def test_ecc_coding_skills_install_with_their_reference_files(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("ecc_skills")
    skills = tmp_path / "skills"
    assert {path.parent.name for path in skills.glob("*/SKILL.md")} == ECC_SKILLS
    # SKILL.md links to this file; a skill copied without it points at nothing.
    assert (skills / "security-review" / "cloud-infrastructure-security.md").is_file()


def test_project_work_runs_in_coding_mode(monkeypatch):
    seen = {}

    async def run_task(text, **options):
        seen.update(options)
        return {"ok": True}

    monkeypatch.setattr(hermes_tasks, "run_task", run_task)
    monkeypatch.setattr(projects, "lookup", lambda identity: {"id": identity, "path": "."})
    asyncio.run(projects.work("p1", "testlarni tuzat"))
    assert seen["reasoning"] == "high"
    assert seen["timeout"] == projects.CODING_SECONDS >= 1800
