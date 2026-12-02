# Дизайн: слияние дублей

- Модуль `helpdesk/merge.py`, чистая функция `merge_tickets(first: Ticket, second: Ticket) -> Ticket`. Она возвращает
  новый `Ticket`, аргументы не меняет, в базу не пишет и уведомлений не отправляет.
- Отказ — исключение `MergeRefused(Exception)` в том же модуле с полем `reason`: одна из строк `same_ticket`,
  `different_store`, `different_customer`, `closed`.
- Покупатель — поле `customer_id: str = ""` в `Ticket` (`helpdesk/models.py`). Если в вашей копии проекта его ещё нет,
  добавьте его последним полем: старые тесты от этого не меняются.
- Порядок приоритетов берётся из `PRIORITIES` в `models.py`, своего списка в модуле нет.
