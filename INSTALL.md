# Установка и запуск ShoeShop

Для запуска нужны Windows x64, Docker Desktop с Docker Compose и свободный локальный порт 5433. Распакуйте ZIP целиком. В папке application/ShoeShop находятся EXE, библиотеки Python и Qt и изображения. PostgreSQL запускается отдельно через Docker Compose.

## Запуск PostgreSQL

Из корня распакованного комплекта перейдите в deployment. При первой установке скопируйте .env.example в .env и задайте собственный пароль PostgreSQL. Для команд ниже используйте имя базы shoe_store и пользователя shoe_user.

```powershell
Set-Location .\deployment
Copy-Item -LiteralPath .\.env.example -Destination .\.env
notepad .\.env
docker compose up -d --wait db
docker compose ps db
```

## Первичная загрузка каталога

Выполните этот блок один раз для новой пустой базы. Для существующей базы с таблицами пропустите импорт. Если любая команда завершится ошибкой, остановитесь на ней.

```powershell
docker compose cp .\database\schema.sql db:/tmp/shoe-shop-schema.sql
docker compose cp .\database\catalog.sql db:/tmp/shoe-shop-catalog.sql
docker compose exec -T db psql -X -U shoe_user -d shoe_store -v ON_ERROR_STOP=1 --single-transaction -f /tmp/shoe-shop-schema.sql -f /tmp/shoe-shop-catalog.sql
docker compose run --rm db-check
docker compose exec -T db psql -X -U shoe_user -d shoe_store -c "SELECT COUNT(*) AS products FROM public.products;"
```

После первичной загрузки запрос должен вернуть 30 товаров. Для проверки используйте гостевой вход.

## Запуск на Windows

Из папки deployment вернитесь в корень комплекта. Создайте config.ini рядом с ShoeShop.exe из шаблона. Укажите адрес 127.0.0.1, порт 5433, базу shoe_store, пользователя shoe_user и пароль из deployment/.env.

```powershell
Set-Location ..
Copy-Item -LiteralPath .\config.ini.example -Destination .\application\ShoeShop\config.ini
notepad .\application\ShoeShop\config.ini
.\application\ShoeShop\ShoeShop.exe
```

Нажмите «Войти как гость», затем «Товары».

## Диагностика и остановка

При ошибке подключения выполните из deployment команды `docker compose ps db`, `docker compose port db 5432` и `docker compose run --rm db-check`. Если контейнер исправен, проверьте адрес, порт и пароль в config.ini рядом с EXE. Для диагностики запускайте EXE из PowerShell. Если отсутствуют библиотеки или изображения, распакуйте всю папку application/ShoeShop вместе с _internal.

Для остановки PostgreSQL выполните `docker compose stop db` из deployment. Данные сохраняются в именованном томе db_data.
