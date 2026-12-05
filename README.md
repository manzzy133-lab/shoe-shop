# Магазин обуви

Учебное настольное приложение демонстрационного экзамена. В нём можно просматривать каталог обуви и работать с заказами. Данные хранятся в PostgreSQL, интерфейс написан на PyQt5.

## Файлы проекта

- `src/main.py` — точка входа приложения.
- `src/` — код каталога, заказов и входа.
- `forms/` и `ui/` — формы интерфейса.
- `database/schema.sql` — схема базы данных.
- `database/data_import.py` — импорт данных из Excel.
- `images/` — логотип, иконка и фотографии товаров.
- `config.ini.example` — образец настроек подключения.

## Подготовка и запуск в Windows

1. Установите Python 3.10 и PostgreSQL.
2. Откройте PowerShell в корневой папке проекта и выполните:

   ```powershell
   py -3.10 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Создайте базу `obuv_store`. В pgAdmin откройте Query Tool для этой базы и выполните `database/schema.sql`.
4. Скопируйте `config.ini.example` в `config.ini` и укажите свои параметры PostgreSQL. Файл `config.ini` хранится локально.
5. Для заполнения каталога нужны исходные таблицы Excel. Скрипт импорта читает исходные Excel-файлы из папки resources в корне проекта.
6. Из корневой папки проекта запустите приложение:

   ```powershell
   .\.venv\Scripts\python.exe -m src.main
   ```
## Запуск PostgreSQL через Docker Compose

1. Скопируйте `.env.example` в `.env` и задайте собственный пароль PostgreSQL.
2. Запустите `docker compose up -d --build` и проверьте состояние командой `docker compose ps -a`.
3. Для новой базы загрузите схему:

   ```powershell
   docker compose cp .\database\schema.sql db:/tmp/shoe-shop-schema.sql
   docker compose exec -T db psql -U shoe_user -d shoe_store -v ON_ERROR_STOP=1 --single-transaction -f /tmp/shoe-shop-schema.sql
   docker compose run --rm db-check
   ```

4. Заполните локальный `config.ini` по образцу. Для Windows используйте `127.0.0.1:5433`, базу `shoe_store`, пользователя `shoe_user` и пароль из `.env`. Внутри Docker сервис `db-check` обращается к `db:5432`.
5. Для импорта товаров положите исходные Excel-файлы в `resources` и запустите `python database/data_import.py` из окружения приложения. Затем запустите магазин командой `python -m src.main`.

