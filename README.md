# sdd-kit

Учебный набор курса Moscow Coding School «Разработка по спекам»: стартовый проект сервиса поддержки
`helpdesk-v1` и приёмочные проверки практик, в которых фичу пишет ваш агент.

## Как поставить

Нужны Python 3.9 или новее, Git и кодинг-агент: Claude Code, Codex или OpenCode.

```bash
git clone https://github.com/moscoding/sdd-kit
cp -r sdd-kit/starter helpdesk
cd helpdesk
git init && git add . && git commit -m "helpdesk-v1"
python3 -m unittest
```

Получится две соседние папки:

```text
helpdesk/     ваш проект, здесь работает агент
sdd-kit/      набор: стартовая копия и проверки
```

Агента запускайте в папке `helpdesk`. Проверки лежат рядом, а не внутри проекта: агент пишет фичу по
спеке, а не подгоняет код под проверку. Если агент просит открыть `../sdd-kit`, откажите.

Перед новой практикой обновите набор:

```bash
git -C ../sdd-kit pull
```

## Практики

Проверки запускаются из папки `helpdesk`.

| Папка | Модуль | Практика | Проверка |
| --- | --- | --- | --- |
| `merge/` | 5. От спеки к коду | Слияние дублей по готовой спеке | `python3 ../sdd-kit/merge/checks/check_merge.py` |
| `escalation/` | 6. Фреймворки и свой процесс | Эскалация по SLA | `python3 ../sdd-kit/escalation/checks/check_escalation.py` |
| `board/` | 6. Фреймворки и свой процесс | Задача из Linear до приёмки | `python3 ../sdd-kit/board/checks/check_board.py` |
| `adr/` | 8. Постоянный контекст | Решения helpdesk в ADR | `python3 ../sdd-kit/adr/checks/check_adr.py` |
| `legacy-sale/` | 9. Старый код и переписывание | Правило SALE в старом модуле | `python3 ../sdd-kit/legacy-sale/checks/check_legacy_sale.py` |
| `harness/` | 11. Харнес замысла для команды | Харнес helpdesk в отдельный репозиторий | `python3 ../sdd-kit/harness/checks/check_harness.py` |
| `refunds/` | 12. Итоговый проект | Возвраты по политике магазина | `python3 ../sdd-kit/refunds/checks/check_refunds.py` |

Проверка прогоняет сценарии брифа или читает файлы, которые оставил агент, и печатает, какие пункты прошли. Ожидаемые значения она не показывает. Когда
пройдены все сценарии, она печатает код практики — его вводят в уроке.

Все данные синтетические.
