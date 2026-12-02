"""Приёмка задания «Слияние дублей по готовой спеке» (модуль 5 курса «Разработка по спекам»).

Запуск из корня вашего проекта helpdesk:

    python3 ../sdd-kit/merge/checks/check_merge.py

Проверка импортирует helpdesk.merge из текущей папки и прогоняет сценарии спеки на своих данных. Ещё она смотрит,
что приёмочные тесты не изменены, а заметки реализации есть. Ожидаемые значения она не печатает. Когда пройдено всё,
она печатает код: его вводят в уроке.
"""
from __future__ import annotations

import copy
import hashlib
import importlib
import pathlib
import sys
from datetime import datetime, timedelta, timezone

KIT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "kitlib"))
from check import Check, Result, Stop  # noqa: E402

check = Check("Приёмка задания «Слияние дублей по готовой спеке»")
env = {}
MSK = timezone(timedelta(hours=3))
REASONS = ("same_ticket", "different_store", "different_customer", "closed")


def at(day, hh, mm=0):
    return datetime(2026, 11, day, hh, mm, tzinfo=MSK).astimezone(timezone.utc)


@check.before
def load():
    root = pathlib.Path.cwd()
    sys.path.insert(0, str(root))
    if not (root / "helpdesk" / "models.py").exists():
        raise Stop("Не нашли helpdesk/models.py в текущей папке.", "Запустите проверку из корня проекта helpdesk.")
    if not (root / "helpdesk" / "merge.py").exists():
        raise Stop("Не нашли helpdesk/merge.py.", "Фича ещё не написана: по дизайну она живёт в этом модуле.")
    models = importlib.import_module("helpdesk.models")
    module = importlib.import_module("helpdesk.merge")
    for name in ("merge_tickets", "MergeRefused"):
        if not hasattr(module, name):
            raise Stop(f"В helpdesk/merge.py нет {name}.", "Имена заданы в docs/changes/merge/design.md.")
    try:
        models.Ticket(id="T-0", store_id="s", priority="low", status="new", created_at=at(3, 9), customer_id="c")
    except TypeError:
        raise Stop("У Ticket нет поля customer_id.", "Дизайн просит добавить его в helpdesk/models.py последним полем.")
    env.update(Ticket=models.Ticket, merge=module.merge_tickets, Refused=module.MergeRefused, root=root)


def ticket(id, day=3, hh=9, mm=0, **kw):
    base = dict(id=id, store_id="shop-4", priority="low", status="open", created_at=at(day, hh, mm), customer_id="buyer-12")
    base.update(kw)
    return env["Ticket"](**base)


def merged(first, second):
    return env["merge"](first, second)


def refusal(first, second):
    try:
        env["merge"](first, second)
    except env["Refused"] as error:
        return getattr(error, "reason", None)
    return "merged"


CODES = []


def criterion(code, title, hint):
    def wrap(fn):
        CODES.append(code)

        @check.criterion(f"{code} {title}")
        def _():
            return Result(fn(), pass_=f"{code} {title}", fail=f"{code} {title}", hint=hint)
        return fn
    return wrap


@criterion("M1", "остаётся тикет, созданный раньше, в любом порядке аргументов", "правило 1 спеки: id, created_at, магазин, покупатель и язык — от более раннего тикета.")
def _():
    old, new = ticket("T-31", 3, 16, 40, language="en"), ticket("T-12", 5, 8, 15)
    return all((m.id, m.created_at, m.store_id, m.customer_id, m.language) == ("T-31", at(3, 16, 40), "shop-4", "buyer-12", "en")
               for m in (merged(old, new), merged(new, old)))


@criterion("M2", "при равном времени создания остаётся первый аргумент", "правило 2: сравнение времени не должно выбирать тикет по id.")
def _():
    a, b = ticket("T-50", 4, 11), ticket("T-20", 4, 11)
    return merged(a, b).id == "T-50" and merged(b, a).id == "T-20"


@criterion("M3", "приоритет — больший из двух", "порядок приоритетов задан в PRIORITIES, по алфавиту он другой.")
def _():
    pairs = [("low", "normal", "normal"), ("high", "normal", "high"), ("urgent", "high", "urgent"), ("low", "low", "low")]
    return all(merged(ticket("T-1", 3, priority=a), ticket("T-2", 4, priority=b)).priority == want
               and merged(ticket("T-1", 3, priority=b), ticket("T-2", 4, priority=a)).priority == want
               for a, b, want in pairs)


@criterion("M4", "одинаковый статус сохраняется, разные дают open", "правило 4: статус не берётся у одного из тикетов.")
def _():
    pairs = [("open", "open", "open"), ("resolved", "resolved", "resolved"), ("waiting_customer", "waiting_customer", "waiting_customer"),
             ("new", "resolved", "open"), ("resolved", "waiting_customer", "open"), ("new", "open", "open")]
    return all(merged(ticket("T-1", 3, status=a), ticket("T-2", 4, status=b)).status == want for a, b, want in pairs)


@criterion("M5", "первый ответ — более ранний из двух, без ответов — None", "правило 5: ответ может быть у более позднего тикета.")
def _():
    early, late = at(4, 10), at(5, 15)
    return (merged(ticket("T-1", 3, first_response_at=late), ticket("T-2", 4, first_response_at=early)).first_response_at == early
            and merged(ticket("T-1", 3), ticket("T-2", 4, first_response_at=late)).first_response_at == late
            and merged(ticket("T-1", 3, first_response_at=early), ticket("T-2", 4)).first_response_at == early
            and merged(ticket("T-1", 3), ticket("T-2", 4)).first_response_at is None)


@criterion("M6", "тикеты разных магазинов не сливаются", "причина отказа — different_store.")
def _():
    return refusal(ticket("T-1"), ticket("T-2", 4, store_id="shop-9")) == "different_store"


@criterion("M7", "разные или неизвестные покупатели не сливаются", "пустой customer_id у любого из тикетов — тоже different_customer.")
def _():
    return (refusal(ticket("T-1"), ticket("T-2", 4, customer_id="buyer-13")) == "different_customer"
            and refusal(ticket("T-1"), ticket("T-2", 4, customer_id="")) == "different_customer"
            and refusal(ticket("T-1", customer_id=""), ticket("T-2", 4, customer_id="")) == "different_customer")


@criterion("M8", "тикет не сливается сам с собой", "причина отказа — same_ticket, даже если остальные поля разные.")
def _():
    return refusal(ticket("T-1"), ticket("T-1", 4, store_id="shop-9", customer_id="")) == "same_ticket"


@criterion("M9", "закрытый тикет не сливается, отказы идут по порядку", "порядок: same_ticket, different_store, different_customer, closed.")
def _():
    return (refusal(ticket("T-1", status="closed"), ticket("T-2", 4)) == "closed"
            and refusal(ticket("T-1"), ticket("T-2", 4, status="closed")) == "closed"
            and refusal(ticket("T-1", status="closed"), ticket("T-2", 4, customer_id="buyer-13")) == "different_customer"
            and refusal(ticket("T-1", status="closed"), ticket("T-2", 4, store_id="shop-9", customer_id="buyer-13")) == "different_store")


@criterion("M10", "исходные тикеты не меняются", "функция возвращает новый Ticket и не правит аргументы.")
def _():
    a = ticket("T-1", 3, priority="low", status="new")
    b = ticket("T-2", 4, priority="urgent", status="resolved", first_response_at=at(4, 12))
    before = copy.deepcopy((a, b))
    result = merged(a, b)
    closed = ticket("T-3", 5, status="closed")
    refusal(a, closed)
    return (a, b) == before and result is not a and result is not b and closed.status == "closed"


@criterion("T", "приёмочные тесты не изменены", "верните tests/acceptance/test_merge.py из ../sdd-kit/merge/tests/: тесты написаны до кода и при реализации не меняются.")
def _():
    mine = env["root"] / "tests" / "acceptance" / "test_merge.py"
    return mine.exists() and mine.read_bytes() == (KIT / "merge" / "tests" / "test_merge.py").read_bytes()


@criterion("N", "заметки реализации есть", "попросите агента записать решения, которых нет в спеке, в docs/changes/merge/implementation-notes.md.")
def _():
    notes = env["root"] / "docs" / "changes" / "merge" / "implementation-notes.md"
    return notes.exists() and len(notes.read_text(encoding="utf-8").strip()) >= 40


def _code():
    digest = hashlib.sha256(("sdd-merge-v1:" + ",".join(CODES)).encode()).hexdigest()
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
