"""Приёмка задания «Харнес helpdesk в отдельный репозиторий» (модуль 11 курса «Разработка по спекам»).

Запуск из корня вашего проекта helpdesk:

    python3 ../sdd-kit/harness/checks/check_harness.py

Рядом с проектом проверка ждёт две папки: ../helpdesk-harness (харнес) и ../helpdesk-2 (чистая копия стартового
проекта, куда харнес поставлен). Она смотрит, что в харнесе нет данных проекта, что папку записей каждый проект
задаёт сам и что оба проекта стоят на одной версии скила. Когда пройдено всё, она печатает код: его вводят в уроке.
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import subprocess
import sys

KIT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "kitlib"))
from check import Check, Result, Stop  # noqa: E402

check = Check("Приёмка задания «Харнес helpdesk в отдельный репозиторий»")
env = {}
RECORD = re.compile(r"^\d{4}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
STATUS = re.compile(r"^Статус: (предложено|принято|отклонено|заменено на \d{4}|принято, частично заменено на \d{4})$", re.MULTILINE)
# Слова проекта helpdesk: в общем харнесе им не место.
PROJECT_WORDS = (r"helpdesk", r"тикет", r"\bSLA\b", r"копейк", r"копеек", r"магазин")


def git(folder, *args):
    run = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True, timeout=60)
    return run.stdout.strip() if run.returncode == 0 else None


def skill_of(project):
    for base in (".agents", ".claude"):
        path = project / base / "skills" / "adr" / "SKILL.md"
        if path.is_file():
            return path
    return None


def setting(project, name):
    """Строка «Имя: значение» из AGENTS.md проекта; значение без кавычек-обратных апострофов."""
    path = project / "AGENTS.md"
    if not path.is_file():
        return None
    found = re.search(rf"^{name}:\s*`?([^`\n]+?)`?\s*$", path.read_text(encoding="utf-8"), re.MULTILINE)
    return found.group(1).strip() if found else None


def records_of(project):
    folder = setting(project, "Записи решений")
    if not folder:
        return None, []
    path = (project / folder.strip("/")).resolve()
    if project.resolve() not in path.parents or not path.is_dir():
        return path, []
    return path, sorted(item for item in path.iterdir() if item.is_file() and RECORD.match(item.name))


def harness_files():
    root = env["harness"]
    return [path for path in root.rglob("*") if path.is_file() and ".git" not in path.relative_to(root).parts]


@check.before
def load():
    root = pathlib.Path.cwd()
    if not (root / "helpdesk" / "models.py").exists():
        raise Stop("Не нашли helpdesk/models.py в текущей папке.", "Запустите проверку из корня проекта helpdesk.")
    harness, second = root.parent / "helpdesk-harness", root.parent / "helpdesk-2"
    if not harness.is_dir():
        raise Stop("Не нашли папку ../helpdesk-harness.", "Харнес лежит рядом с проектом, в своей папке и своём репозитории.")
    if not (second / "helpdesk" / "models.py").exists():
        raise Stop("Не нашли проект ../helpdesk-2.", "Это чистая копия стартового проекта: cp -r ../sdd-kit/starter ../helpdesk-2.")
    env.update(root=root, harness=harness, second=second)


CODES = []


def criterion(code, title, hint):
    def wrap(fn):
        CODES.append(code)

        @check.criterion(f"{code} {title}")
        def _():
            return Result(bool(fn()), pass_=f"{code} {title}", fail=f"{code} {title}", hint=hint)
        return fn
    return wrap


@criterion("H1", "харнес — отдельный репозиторий с коммитом и тегом версии", "в ../helpdesk-harness: git init, коммит и тег вида v0.1.0.")
def _():
    harness = env["harness"]
    top = git(harness, "rev-parse", "--show-toplevel")
    tags = git(harness, "tag", "--list")
    return (bool(top) and pathlib.Path(top).resolve() == harness.resolve() and bool(git(harness, "rev-parse", "HEAD"))
            and bool(tags) and any(re.match(r"^v\d+\.\d+\.\d+$", tag) for tag in tags.splitlines()))


@criterion("H2", "в харнесе лежат скил adr, образец записи и инструкция установки", "нужны skills/adr/SKILL.md, skills/adr/template.md и INSTALL.md в корне, все в коммите.")
def _():
    harness = env["harness"]
    tracked = set((git(harness, "ls-files") or "").splitlines())
    return all(name in tracked and (harness / name).is_file() for name in ("skills/adr/SKILL.md", "skills/adr/template.md", "INSTALL.md"))


@criterion("H3", "в харнесе нет записей решений проекта", "записи остаются в проекте: в харнесе не должно быть файлов вида 0001-имя.md.")
def _():
    return not any(RECORD.match(path.name) for path in harness_files())


@criterion("H4", "в текстах харнеса нет слов проекта helpdesk", "уберите из скила название проекта и его предметные слова: тикеты, магазины, SLA, копейки. Примеры замените общими.")
def _():
    for path in harness_files():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if any(re.search(word, text, re.IGNORECASE) for word in PROJECT_WORDS):
            return False
    return True


@criterion("H5", "скил не знает папку записей заранее", "в харнесе нет пути docs/adr: скил читает папку из строки «Записи решений» в AGENTS.md проекта.")
def _():
    skill = env["harness"] / "skills" / "adr" / "SKILL.md"
    if not skill.is_file():
        return False
    texts = [path.read_text(encoding="utf-8", errors="ignore") for path in harness_files()]
    return not any("docs/adr" in text for text in texts) and "Записи решений" in skill.read_text(encoding="utf-8")


@criterion("H6", "во втором проекте стоит тот же скил, байт в байт", "установка копирует файлы без правок. Если агент поправил скил под проект, верните копию из харнеса.")
def _():
    source = env["harness"] / "skills" / "adr" / "SKILL.md"
    mine = skill_of(env["second"])
    return source.is_file() and bool(mine) and mine.read_bytes() == source.read_bytes()


@criterion("H7", "второй проект сам задал папку записей, и это не docs/adr", "в ../helpdesk-2/AGENTS.md строка «Записи решений: docs/decisions/»; папка существует, папки docs/adr в проекте нет.")
def _():
    folder, _records = records_of(env["second"])
    return bool(folder) and folder.is_dir() and folder != (env["second"] / "docs" / "adr").resolve() and not (env["second"] / "docs" / "adr").exists()


@criterion("H8", "во втором проекте скил ведёт свою запись решения", "в ../helpdesk-2 попросите агента записать одно решение: файл 0001-имя.md со статусом и тремя разделами появится в папке записей.")
def _():
    _folder, records = records_of(env["second"])
    if not records or records[0].name[:4] != "0001":
        return False
    text = records[0].read_text(encoding="utf-8")
    mine = {path.read_bytes() for path in records_of(env["root"])[1]}
    return (bool(STATUS.search(text)) and all(f"## {name}" in text for name in ("Контекст", "Решение", "Последствия"))
            and records[0].read_bytes() not in mine)


@criterion("H9", "helpdesk переведён на скил из харнеса, записи остались на месте", "поставьте харнес и в helpdesk: тот же скил байт в байт, в AGENTS.md строка «Записи решений: docs/adr/», записи не тронуты.")
def _():
    source = env["harness"] / "skills" / "adr" / "SKILL.md"
    mine = skill_of(env["root"])
    folder, records = records_of(env["root"])
    return (source.is_file() and bool(mine) and mine.read_bytes() == source.read_bytes()
            and folder == (env["root"] / "docs" / "adr").resolve() and len(records) >= 2)


@criterion("H10", "оба проекта записали версию харнеса, и такой тег есть", "в AGENTS.md обоих проектов строка «Версия харнеса: v0.1.0» с тегом из ../helpdesk-harness.")
def _():
    tags = set((git(env["harness"], "tag", "--list") or "").splitlines())
    versions = [setting(project, "Версия харнеса") for project in (env["root"], env["second"])]
    return all(version and version in tags for version in versions) and versions[0] == versions[1]


def _code():
    digest = hashlib.sha256(("sdd-harness-v1:" + ",".join(CODES)).encode()).hexdigest()
    return int(digest, 16) % 900000 + 100000


def _run_with_code():
    try:
        check.run()
    except SystemExit as exit_:
        if exit_.code == 0:
            print(f"Код практики: {_code()}")
        raise


if __name__ == "__main__":
    _run_with_code()
