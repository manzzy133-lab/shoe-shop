import os
import sys
import time

import psycopg2

for attempt in range(1, 11):
    try:
        with psycopg2.connect(
            host=os.getenv("DB_HOST", "db"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "shoe_store"),
            user=os.getenv("DB_USER", "shoe_user"),
            password=os.getenv("DB_PASSWORD", ""),
            connect_timeout=3,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT current_database()")
                database_name = cursor.fetchone()[0]
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                      AND table_type = 'BASE TABLE'
                """)
                table_count = cursor.fetchone()[0]

        print(f"OK: база={database_name}; таблиц={table_count}", flush=True)
        sys.exit(0)
    except psycopg2.OperationalError as error:
        print(f"Попытка {attempt}/10: {error}", flush=True)
        if attempt < 10:
            time.sleep(3)

print("Ошибка: подключение к PostgreSQL не установлено", file=sys.stderr)
sys.exit(1)
