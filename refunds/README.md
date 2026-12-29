# refunds

Бриф и критерии вы найдёте в уроке «Приёмка возвратов по политике магазина».
Дополнительная практика 14 «Возвраты по политике магазина» объясняет, как реализовать расчёт со своим агентом.
В практике 15 можно отдельно написать тесты в браузере. Для неё этот проект не нужен.

Фича живёт в `helpdesk/refunds.py`: функция `decide_refund(request, order, policy, now)` возвращает
`RefundDecision` из `helpdesk/models.py`. Проверка из папки `helpdesk`:

```bash
python3 ../sdd-kit/refunds/checks/check_refunds.py
```
