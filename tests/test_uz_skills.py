import re

from personal_agent import onboarding

UZ_SKILLS = {
    "uz-kunlik-brifing", "uz-rasmiy-hujjat", "uz-yigilish-bayonnomasi", "uz-lotin-kirill",
    "uz-hisob-faktura", "uz-savdo-hisoboti", "uz-telegram-post", "uz-shartnoma", "uz-disk-tozalash", "uz-dasturchi", "uz-buxgalter",
}


def test_bundled_skills_install_with_the_instance_command(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    onboarding.install_bundled_skills("instagram_skills")
    installed = {path.parent.name for path in (tmp_path / "skills").glob("*/SKILL.md")}
    assert installed == UZ_SKILLS | {"instagram-smm", "instagram-reel-editor"}
    for name in installed:
        body = (tmp_path / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", body)
        assert front and front.group(1) == name and len(front.group(2)) <= 240
        assert "{{A01}}" not in body
    briefing = (tmp_path / "skills" / "uz-kunlik-brifing" / "SKILL.md").read_text(encoding="utf-8")
    assert "A01-CLI hud news" in briefing
    # A daily briefing that is scheduled once runs only once.
    assert "A01-CLI telegram schedule --kind task --repeat daily" in briefing


def test_accountant_skill_reads_law_live_and_sets_a_monthly_calendar(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    body = (tmp_path / "skills" / "uz-buxgalter" / "SKILL.md").read_text(encoding="utf-8")
    assert "A01-CLI law read -4674902" in body
    assert "A01-CLI bank read FILE" in body and "A01-CLI memory watch-folder PATH" in body
    assert body.count("A01-CLI telegram schedule --kind task --repeat monthly") == 3
