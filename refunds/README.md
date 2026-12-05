# refunds

Итоговый проект «Возвраты по политике магазина». Бриф и критерии — в уроке «Итоговый проект: задание и критерии»,
порядок работы — в уроке-практике с названием проекта.

Фича живёт в `helpdesk/refunds.py`: функция `decide_refund(request, order, policy, now)` возвращает
`RefundDecision` из `helpdesk/models.py`. Проверка из папки `helpdesk`:

```bash
python3 ../sdd-kit/refunds/checks/check_refunds.py
```
