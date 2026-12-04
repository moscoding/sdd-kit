# adr

Задание модуля 8 «Решения helpdesk в ADR». Порядок работы и ответы продакта — в уроке «Записи архитектурных решений
(ADR)».

Здесь лежит скил `adr` для вашего агента, образец записи и две записи из истории проекта: срок первого ответа сначала
считали в календарных часах, потом перешли на рабочие минуты магазина. Скопируйте всё в проект из папки `helpdesk`:

```bash
mkdir -p docs/adr .agents/skills/adr
cp ../sdd-kit/adr/skill/SKILL.md ../sdd-kit/adr/template.md .agents/skills/adr/
cp ../sdd-kit/adr/records/*.md docs/adr/
```

Claude Code ищет скилы проекта в `.claude/skills/`: для него замените в командах `.agents/skills/adr` на
`.claude/skills/adr`.

Проверка из папки `helpdesk`:

```bash
python3 ../sdd-kit/adr/checks/check_adr.py
```

Она читает записи в `docs/adr/` и смотрит, что принятые записи не переписаны, а код не разошёлся с решениями.
