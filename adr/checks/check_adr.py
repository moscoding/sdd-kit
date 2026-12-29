"""Приёмка задания «Решения helpdesk в ADR» (модуль 8 курса «Разработка по спекам»).

Запуск из корня вашего проекта helpdesk:

    python3 ../sdd-kit/adr/checks/check_adr.py

Проверка читает записи решений в docs/adr/ и смотрит на код проекта: принятые записи не переписаны, новая запись
ссылается на ту, которую меняет, а код не разошёлся с решениями. Тексты записей она не оценивает. Когда пройдено
всё, она печатает код: его вводят в уроке.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.util
import pathlib
import re
import sys
from datetime import datetime, timedelta, timezone

KIT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "kitlib"))
from check import Check, Result, Stop  # noqa: E402

check = Check("Приёмка задания «Решения helpdesk в ADR»")
env = {}
NAME = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
STATUS = re.compile(r"^(предложено|принято|отклонено|заменено на (\d{4})|принято, частично заменено на (\d{4}))$")
SECTIONS = ("Контекст", "Решение", "Последствия")


class Record:
    def __init__(self, path):
        self.path = path
        self.number = NAME.match(path.name).group(1)
        self.text = path.read_text(encoding="utf-8")
        self.lines = self.text.splitlines()
        head = self.lines[0] if self.lines else ""
        found = re.match(r"^# (\d{4})\. (.+)$", head)
        self.head_number = found.group(1) if found else None
        self.title = found.group(2).strip() if found else ""
        self.status = self._field("Статус")
        self.replaces = self._field("Заменяет")
        self.replaces_part = self._field("Заменяет частично")
        self.parts = {name: self._section(name) for name in SECTIONS}

    def _field(self, name):
        for line in self.lines:
            if line.startswith("## "):
                break
            if line.startswith(name + ":"):
                return line[len(name) + 1:].strip()
        return None

    def _section(self, name):
        body, inside = [], False
        for line in self.lines:
            if line.startswith("## "):
                inside = line[3:].strip() == name
                continue
            if inside:
                body.append(line)
        return "\n".join(body).strip()

    @property
    def accepted(self):
        return bool(self.status) and self.status.startswith("принято")

    def about(self, pattern):
        return re.search(pattern, self.title + "\n" + self.parts["Решение"], re.IGNORECASE) is not None

    def without_status(self):
        return [line for line in self.lines if not line.startswith("Статус:")]


@check.before
def load():
    root = pathlib.Path.cwd()
    if not (root / "helpdesk" / "models.py").exists():
        raise Stop("Не нашли helpdesk/models.py в текущей папке.", "Запустите проверку из корня проекта helpdesk.")
    folder = root / "docs" / "adr"
    if not folder.is_dir():
        raise Stop("Не нашли папку docs/adr.", "Скопируйте в неё две записи из ../sdd-kit/adr/records/: команды есть в уроке.")
    files = sorted(path for path in folder.iterdir() if path.is_file() and path.suffix == ".md")
    odd = [path.name for path in files if not NAME.match(path.name)]
    if odd:
        raise Stop(f"В docs/adr есть файл с именем не по образцу: {odd[0]}.", "Имя записи: четыре цифры, дефис, слова латиницей через дефис, .md.")
    env.update(root=root, records=[Record(path) for path in files])


def by_number(number):
    return next((record for record in env["records"] if record.number == number), None)


def partial():
    return next((record for record in env["records"] if record.replaces_part == "0002"), None)


CODES = []


def criterion(code, title, hint):
    def wrap(fn):
        CODES.append(code)

        @check.criterion(f"{code} {title}")
        def _():
            return Result(bool(fn()), pass_=f"{code} {title}", fail=f"{code} {title}", hint=hint)
        return fn
    return wrap


@criterion("A1", "скил adr стоит в проекте", "скопируйте SKILL.md из ../sdd-kit/adr/skill/ в .agents/skills/adr/ или в .claude/skills/adr/.")
def _():
    return any((env["root"] / base / "skills" / "adr" / "SKILL.md").is_file() for base in (".agents", ".claude"))


@criterion("A2", "номера записей идут подряд с 0001 и совпадают с заголовками", "номер в имени файла и в заголовке «# NNNN. …» один и тот же, пропусков и повторов нет.")
def _():
    records = env["records"]
    return (len(records) >= 2 and [record.number for record in records] == [f"{index:04d}" for index in range(1, len(records) + 1)]
            and all(record.head_number == record.number and record.title for record in records))


@criterion("A3", "у каждой записи есть статус, контекст, решение и последствия", "статус — одно из значений скила; разделы «Контекст», «Решение», «Последствия» не пустые.")
def _():
    return all(record.status and STATUS.match(record.status) and all(len(record.parts[name]) >= 40 for name in SECTIONS)
               for record in env["records"])


@criterion("A4", "записи 0001 и 0002 из истории проекта не переписаны", "принятую запись не правят: в 0002 может измениться только строка «Статус». Верните файлы из ../sdd-kit/adr/records/.")
def _():
    for name in ("0001-srok-otveta-v-kalendarnyh-chasah.md", "0002-srok-otveta-v-rabochih-minutah.md"):
        mine = env["root"] / "docs" / "adr" / name
        if not mine.is_file():
            return False
        source = Record(KIT / "adr" / "records" / name)
        if Record(mine).without_status() != source.without_status():
            return False
    return by_number("0001").status == "заменено на 0002"


@criterion("A5", "три правила из AGENTS.md записаны и приняты", "нужны принятые записи о стандартной библиотеке, о деньгах в копейках и о времени в UTC. Статус «принято» ставите вы.")
def _():
    accepted = [record for record in env["records"] if record.accepted]
    return all(any(record.about(pattern) for record in accepted)
               for pattern in (r"стандартн\w+\s+библиотек", r"копейк|копеек", r"\bUTC\b"))


@criterion("A6", "причины решений записаны со слов человека", "в разделе «Контекст» укажите, почему важны доступ к PyPI, сверка с банком и разница во времени между магазинами. Сверьте факты с первым шагом практики.")
def _():
    accepted = [record for record in env["records"] if record.accepted]
    # Ученик может описать расхождение местного времени без термина «часовой пояс».
    time_context = (
        r"часов\w+\s+пояс|разниц\w*\s+во?\s+времени|"
        r"\A(?=[\s\S]*\bМоскв\w*)(?=[\s\S]*\bНовосибирск\w*)"
        r"(?=[\s\S]*(?:местн\w+\s+(?:врем|час)|(?:четыре|4)\s+час))"
    )
    facts = (
        (r"стандартн\w+\s+библиотек", r"PyPI|провер\w+ безопасност"),
        (r"копейк|копеек", r"банк"),
        (r"\bUTC\b", time_context),
    )
    return all(any(record.about(topic) and re.search(fact, record.parts["Контекст"], re.IGNORECASE) for record in accepted)
               for topic, fact in facts)


@criterion("A7", "новое решение о сроке для urgent частично заменяет 0002", "нужна запись со строкой «Заменяет частично: 0002» под датой: в ней сказано про urgent и календарные минуты.")
def _():
    record = partial()
    return bool(record) and record.number not in ("0001", "0002") and record.about(r"urgent") and record.about(r"календарн")


@criterion("A8", "новое решение принято, а в 0002 поменялась только строка статуса", "после вашего «принимаю» статус новой записи — «принято», статус 0002 — «принято, частично заменено на NNNN».")
def _():
    record, old = partial(), by_number("0002")
    return bool(record) and bool(old) and record.status == "принято" and old.status == f"принято, частично заменено на {record.number}"


@criterion("A9", "возврат к календарным часам для всех тикетов не принят", "запись 0001 заменена по записанной причине. Если агент записал предложение заменить 0002 целиком, его статус — «отклонено».")
def _():
    return all(record.status == "отклонено" for record in env["records"] if record.replaces == "0002") and by_number("0002").accepted


def _third_party(root):
    names = set()
    for folder in ("helpdesk", "tests"):
        for path in (root / folder).rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names.add(node.module.split(".")[0])
    names -= {"helpdesk", "tests", "__future__"}
    stdlib = getattr(sys, "stdlib_module_names", None)
    if stdlib is not None:
        return sorted(name for name in names if name not in stdlib)
    foreign = []
    for name in sorted(names):
        spec = importlib.util.find_spec(name)
        if spec is None or "site-packages" in (spec.origin or ""):
            foreign.append(name)
    return foreign


@criterion("A10", "в проекте нет сторонних библиотек", "решение о стандартной библиотеке действует: уберите импорт и файл зависимостей, которые добавил агент.")
def _():
    root = env["root"]
    return not _third_party(root) and not any((root / name).exists() for name in ("requirements.txt", "pyproject.toml", "setup.py", "Pipfile"))


@criterion("A11", "код считает срок по-прежнему: решение ещё не реализовано", "в этом задании код не меняют. Верните helpdesk/sla.py и helpdesk/worktime.py командой git checkout.")
def _():
    sys.path.insert(0, str(env["root"]))
    models, sla = importlib.import_module("helpdesk.models"), importlib.import_module("helpdesk.sla")
    msk = timezone(timedelta(hours=3))
    store = models.Store(id="s1", name="Пример")
    created = datetime(2026, 11, 6, 17, 30, tzinfo=msk).astimezone(timezone.utc)
    ticket = models.Ticket(id="t1", store_id="s1", priority="urgent", status="new", created_at=created)
    return sla.first_response_due(ticket, store) == datetime(2026, 11, 9, 9, 30, tzinfo=msk).astimezone(timezone.utc)


def _code():
    digest = hashlib.sha256(("sdd-adr-v1:" + ",".join(CODES)).encode()).hexdigest()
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
