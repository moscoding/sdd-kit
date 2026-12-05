# merge

Практика модуля 5 «Слияние дублей по готовой спеке». Порядок работы — в уроке-практике с этим названием.

Здесь лежит то, что вы передаёте агенту: спека изменения `spec.md`, дизайн `design.md` и приёмочные тесты в `tests/`.
Скопируйте их в проект из папки `helpdesk`:

```bash
mkdir -p docs/changes/merge tests/acceptance
cp ../sdd-kit/merge/spec.md ../sdd-kit/merge/design.md docs/changes/merge/
cp ../sdd-kit/merge/tests/*.py tests/acceptance/
```

Фича живёт в `helpdesk/merge.py`: функция `merge_tickets(first, second)` возвращает слитый `Ticket` или поднимает
`MergeRefused`. Проверка из папки `helpdesk`:

```bash
python3 ../sdd-kit/merge/checks/check_merge.py
```

Она прогоняет сценарии спеки на своих данных и смотрит, что приёмочные тесты не изменены, а заметки реализации есть.
