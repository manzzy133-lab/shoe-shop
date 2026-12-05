from connection import get_connection


def create_tables():
    with open('schema.sql', 'r', encoding='utf-8') as f:
        sql = f.read()

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(sql)
        conn.commit()
        print("Таблицы успешно созданы")
    except Exception as e:
        print(f"Ошибка при создании таблиц: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()


def update_sequences():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("SELECT setval('orders_id_seq', (SELECT COALESCE(MAX(id), 0) FROM orders))")

        tables = ['users', 'pickup_points', 'categories', 'manufacturers', 'suppliers', 'order_items']
        for table in tables:
            cur.execute(f"SELECT setval('{table}_id_seq', (SELECT COALESCE(MAX(id), 0) FROM {table}))")

        conn.commit()
        print("Последовательности обновлены")
    except Exception as e:
        print(f"Ошибка при обновлении последовательностей: {e}")
        conn.rollback()
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    create_tables()
    update_sequences()