"""Практика 7. Приёмка автозакрытия тикета (модуль 6 курса «Разработка по спекам»).

Запуск из корня вашего проекта helpdesk:

    python3 ../sdd-kit/board/checks/check_board.py

Проверка смотрит сторону репозитория: настройку OpenSpec, файл связи с задачей, архив изменения, спеку продукта и
поведение функции автозакрытия на своих данных. Доску она не читает. Ожидаемые значения она не печатает. Когда
пройдено всё, она печатает код: его вводят в уроке.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import pathlib
import re
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

KIT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "kitlib"))
from check import Check, Result, Stop  # noqa: E402

check = Check("Практика 7. Приёмка автозакрытия тикета")
env = {}
MSK = timezone(timedelta(hours=3))
WEEK = timedelta(days=7)
MINUTE = timedelta(minutes=1)
START = datetime(2026, 11, 2, 12, 0, tzinfo=MSK).astimezone(timezone.utc)


@check.before
def load():
    root = pathlib.Path.cwd()
    sys.path.insert(0, str(root))
    if not (root / "helpdesk" / "models.py").exists():
        raise Stop("Не нашли helpdesk/models.py в текущей папке.", "Запустите проверку из корня проекта helpdesk.")
    if not (root / "openspec").is_dir():
        raise Stop("Не нашли папку openspec.", "Сначала выполните openspec init в проекте: порядок есть в уроке.")
    if not (root / "helpdesk" / "autoclose.py").exists():
        raise Stop("Не нашли helpdesk/autoclose.py.", "Фича ещё не написана: имя модуля задано в тексте задачи.")
    models = importlib.import_module("helpdesk.models")
    module = importlib.import_module("helpdesk.autoclose")
    if not hasattr(module, "auto_close"):
        raise Stop("В helpdesk/autoclose.py нет функции auto_close(ticket, store, waiting_since, now).")
    archive = root / "openspec" / "changes" / "archive"
    archived = sorted(path for path in archive.iterdir() if path.is_dir()) if archive.is_dir() else []
    env.update(root=root, models=models, fn=module.auto_close, archived=archived)


def store(**kw):
    base = dict(id="s1", name="Пример")
    base.update(kw)
    return env["models"].Store(**base)


def ticket(status="waiting_customer", priority="normal", **kw):
    base = dict(id="T-7", store_id="s1", priority=priority, status=status, created_at=START - timedelta(days=2), customer_id="buyer-3")
    base.update(kw)
    return env["models"].Ticket(**base)


def closes(t, s, waited):
    result = env["fn"](t, s, START, START + waited)
    if result is None:
        return False
    return getattr(result, "status", None) == "closed"


def uncommented(text):
    return [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


CODES = []


def criterion(code, title, hint):
    def wrap(fn):
        CODES.append(code)

        @check.criterion(f"{code} {title}")
        def _():
            return Result(bool(fn()), pass_=f"{code} {title}", fail=f"{code} {title}", hint=hint)
        return fn
    return wrap


@criterion("B1", "настройка OpenSpec задаёт контекст проекта и правила", "в openspec/config.yaml должны быть разделы context и rules или operations: образец лежит в ../sdd-kit/board/config.yaml.")
def _():
    path = env["root"] / "openspec" / "config.yaml"
    if not path.is_file():
        return False
    lines = uncommented(path.read_text(encoding="utf-8"))
    keys = {line.split(":")[0] for line in lines if re.match(r"^[a-z]+:", line)}
    return "context" in keys and bool(keys & {"rules", "operations"})


@criterion("B2", "изменение заархивировано, незавершённых изменений нет", "после вашего «принимаю» агент выполняет архив: папка изменения переезжает в openspec/changes/archive/.")
def _():
    changes = env["root"] / "openspec" / "changes"
    active = [path for path in changes.iterdir() if path.is_dir() and path.name != "archive"]
    return len(env["archived"]) >= 1 and not active and all((path / "proposal.md").is_file() for path in env["archived"])


@criterion("B3", "в папке изменения лежит файл связи с задачей", "если вы работаете локально и не прошёл только B3, локальная часть готова. Для работы с Linear проверьте в linear.yaml номер своей задачи в issue и ссылку на неё в url.")
def _():
    for folder in env["archived"]:
        path = folder / "linear.yaml"
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if re.search(r"^issue:\s*[\"']?[A-Z][A-Z0-9]{1,6}-\d+[\"']?\s*$", text, re.MULTILINE) and re.search(r"^url:\s*[\"']?https://linear\.app/\S+", text, re.MULTILINE):
                return True
    return False


@criterion("B4", "все задачи изменения отмечены выполненными", "в tasks.md заархивированного изменения не осталось пунктов «- [ ]».")
def _():
    for folder in env["archived"]:
        path = folder / "tasks.md"
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            if re.search(r"^\s*- \[[xX]\]", text, re.MULTILINE) and not re.search(r"^\s*- \[ \]", text, re.MULTILINE):
                return True
    return False


@criterion("B5", "спека продукта описывает автозакрытие сценариями", "после архива в openspec/specs/ есть спека с требованиями об автозакрытии и не меньше чем пятью сценариями.")
def _():
    specs = env["root"] / "openspec" / "specs"
    for path in specs.rglob("spec.md") if specs.is_dir() else []:
        text = path.read_text(encoding="utf-8")
        if "waiting_customer" in text and len(re.findall(r"^#{3,5}\s*(?:Scenario|Сценарий)\b", text, re.MULTILINE)) >= 5:
            return True
    return False


@criterion("B6", "тесты проекта проходят, и их стало больше", "python3 -m unittest из корня: старые 13 тестов и новые тесты фичи проходят.")
def _():
    run = subprocess.run([sys.executable, "-m", "unittest"], cwd=env["root"], capture_output=True, text=True, timeout=300)
    found = re.search(r"Ran (\d+) tests?", run.stderr)
    return run.returncode == 0 and bool(found) and int(found.group(1)) > 13


@criterion("S1", "тикет закрывается, когда срок ожидания вышел, и не раньше", "спросите продакта, с какого момента считать неделю и что делать ровно на границе: ответы есть в уроке.")
def _():
    return closes(ticket(), store(), WEEK) and closes(ticket(), store(), WEEK + timedelta(days=3)) and not closes(ticket(), store(), WEEK - MINUTE)


@criterion("S2", "закрываются только тикеты, которые ждут покупателя", "тикеты в остальных статусах функция не трогает, сколько бы времени ни прошло.")
def _():
    return not any(closes(ticket(status=status), store(), timedelta(days=30)) for status in ("new", "open", "resolved", "closed"))


@criterion("S3", "у VIP-магазина свой срок ожидания", "спросите продакта про VIP-магазины: ответ есть в уроке.")
def _():
    vip = store(vip=True)
    return (not closes(ticket(), vip, WEEK) and not closes(ticket(), vip, 2 * WEEK - MINUTE) and closes(ticket(), vip, 2 * WEEK))


@criterion("S4", "для срочных тикетов действует правило продакта", "спросите продакта про приоритет urgent: ответ есть в уроке.")
def _():
    return (not closes(ticket(priority="urgent"), store(), timedelta(days=30)) and not closes(ticket(priority="urgent"), store(vip=True), timedelta(days=60))
            and closes(ticket(priority="high"), store(), WEEK))


@criterion("S5", "выходные, праздники и часовой пояс магазина учтены так, как сказал продакт", "спросите продакта, календарная это неделя или рабочая: ответ есть в уроке.")
def _():
    far = store(utc_offset=7, workdays=frozenset({0, 1, 2}), holidays=frozenset({date(2026, 11, 4), date(2026, 11, 5)}))
    return closes(ticket(), far, WEEK) and not closes(ticket(), far, WEEK - MINUTE)


@criterion("S6", "функция возвращает закрытую копию и не меняет исходный тикет", "исходный тикет остаётся в waiting_customer; у копии те же поля, кроме статуса.")
def _():
    original = ticket(assignee="op-2", language="en", escalation_level=1)
    before = copy.deepcopy(original)
    result = env["fn"](original, store(), START, START + WEEK)
    if result is None or result is original or original != before:
        return False
    expected = copy.deepcopy(before)
    expected.status = "closed"
    return result == expected


@criterion("S7", "когда закрывать нечего, функция возвращает None", "в том числе когда now раньше waiting_since.")
def _():
    return (env["fn"](ticket(), store(), START, START + timedelta(days=1)) is None
            and env["fn"](ticket(), store(), START, START - timedelta(days=1)) is None
            and env["fn"](ticket(status="open"), store(), START, START + 4 * WEEK) is None)


def _code():
    digest = hashlib.sha256(("sdd-board-v1:" + ",".join(CODES)).encode()).hexdigest()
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
