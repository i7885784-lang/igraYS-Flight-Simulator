# Игра YSFlight
Работа над аэродинамикой идёт в feature/flight-effects на базе fix/su30sm-control-base-20261115. Перед правкой проверь текущую ветку. Тестовая сборка не утверждена. CURRENT_VERSION.json хранит точку отката.

Пути ниже относятся к feature/flight-effects. Читай только файлы текущей задачи. История в https://github.com/i7885784-lang/igraYS-Flight-Simulator/blob/0265bee83efd52d947600670d76d6ed024ce2f6e/AGENTS.md и PROJECT_HANDOFF.md нужна при поиске конкретного старого решения. Не загружай целиком старые отчёты, архивы и логи.

- Полёт и тесты — changes/su30sm-high-alpha, сборка — .github/workflows/flight-effects.yml.
- Движок — changes/su30sm-nozzle-vector и dist/su30sm-nozzle-vector. Проверка Windows — changes/su30sm-control-base.
- Кадры — screenshots/Su30SM. Исходная игра с шестью самолётами — релиз su30sm-control-base-20261115.
- Для лёгкой копии используй git clone --depth 1 --filter=blob:none --sparse --branch feature/flight-effects и git sparse-checkout set .github/workflows changes/su30sm-high-alpha changes/su30sm-nozzle-vector changes/su30sm-control-base dist/su30sm-nozzle-vector screenshots.

Сохраняй лицензии и авторство. Изменения игры проверяй отдельно от принятой версии. Для выдачи сборки нужны реальные кадры и игровые ZIP Windows x86 и x64. Различай автоматические проверки и одобрение владельца.
