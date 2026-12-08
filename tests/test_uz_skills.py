import re

from personal_agent import onboarding

UZ_SKILLS = {
    "uz-kunlik-brifing", "uz-rasmiy-hujjat", "uz-yigilish-bayonnomasi", "uz-lotin-kirill",
    "uz-hisob-faktura", "uz-savdo-hisoboti", "uz-telegram-post", "uz-shartnoma", "uz-disk-tozalash", "uz-dasturchi", "uz-buxgalter",
    "uz-firma-yordamchi", "uz-smeta", "uz-tender", "uz-uzum",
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


def test_company_setup_skill_saves_a_profile_and_schedules_only_approved_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    body = (tmp_path / "skills" / "uz-firma-yordamchi" / "SKILL.md").read_text(encoding="utf-8")
    assert "A01-CLI memory ingest-text --title \"Korxona profili\"" in body
    assert "only the ones the owner accepts" in body
    assert "--destination digest" in body and "/setprivacy" in body
    assert "A01-CLI customers knowledge mijozlar.md" in body and "A01-CLI customers on" in body
    # Every skill the sector table names must ship with A01.
    shipped = UZ_SKILLS | {"instagram-smm"}
    named = set(re.findall(r"\b(?:uz|instagram)-[a-z-]+", body.split("## 2.")[1].split("## 3.")[0]))
    assert named <= shipped


def test_voice_estimate_skill_never_invents_numbers_and_sends_only_on_approval(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    body = (tmp_path / "skills" / "uz-smeta" / "SKILL.md").read_text(encoding="utf-8")
    assert "A01-CLI memory search" in body and "A01-CLI memory ingest FILE" in body
    assert "narx kerak" in body and "hajm kerak" in body and "[____]" in body
    assert "never fill in a warranty period" in body
    assert "A01-CLI smeta xlsx --input lines.json" in body and "not an Excel formula" in body
    assert "A01-CLI telegram send-file --chat ID --path FILE" in body and "only after the owner" in body
    firm = (tmp_path / "skills" / "uz-firma-yordamchi" / "SKILL.md").read_text(encoding="utf-8")
    assert "uz-smeta" in firm.split("## 2.")[1].split("## 3.")[0]


def test_estimate_requests_point_the_agent_at_the_estimate_skill():
    from personal_agent.hermes_tasks import skill_hint

    assert "uz-smeta" in skill_hint("Chilonzordagi kvartiraga smeta va tijorat taklifi qilib ber")
    assert "uz-smeta" in skill_hint("Сделай смету по ремонту")
    assert "uz-tender" in skill_hint("Beton bo'yicha yangi tenderlar bormi?")
    assert "uz-uzum" in skill_hint("Uzumdagi do'konimda qaysi tovar tugayapti?")
    assert skill_hint("Ertangi uchrashuvni eslat") == ""


def test_tender_skill_searches_the_exchange_and_never_submits(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    body = (tmp_path / "skills" / "uz-tender" / "SKILL.md").read_text(encoding="utf-8")
    assert 'A01-CLI tenders search --words "beton,kran" --new' in body
    assert "A01-CLI telegram schedule --kind task --repeat daily" in body and "only if the owner agrees" in body
    assert "never ask for the ERI password" in body


def test_uzum_skill_reads_the_owner_shop_and_never_takes_the_key_in_chat(tmp_path, monkeypatch):
    monkeypatch.setattr(onboarding, "HERMES_HOME", tmp_path)
    monkeypatch.setattr(onboarding, "command_prefix", lambda: "A01-CLI")
    onboarding.install_bundled_skills("uz_skills")
    body = (tmp_path / "skills" / "uz-uzum" / "SKILL.md").read_text(encoding="utf-8")
    assert "A01-CLI uzum stock --days 7" in body and "A01-CLI uzum sales --days 1" in body
    assert "A01-CLI uzum token" in body and "never ask for the key in chat" in body
    assert "robots.txt" in body and "only if the owner agrees" in body
