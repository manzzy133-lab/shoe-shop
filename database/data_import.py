import pandas as pd
import numpy as np
from datetime import datetime
import re
from connection import get_connection
import warnings
import os


def safe_int(value, default=None):
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return default


def safe_date(date_str, date_format='%Y-%m-%d %H:%M:%S'):
    if pd.isna(date_str):
        return None

    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%d.%m.%Y',
        '%d.%m.%Y %H:%M:%S',
        '%Y-%m-%d'
    ]

    for fmt in formats:
        try:
            return datetime.strptime(str(date_str).strip(), fmt)
        except ValueError:
            continue

    if str(date_str).strip() == '30.02.2025':
        corrected_date = datetime(2025, 2, 28)
        warnings.warn(f"Исправлена некорректная дата: {date_str} -> {corrected_date.strftime('%Y-%m-%d')}")
        return corrected_date

    warnings.warn(f"Некорректный формат даты: {date_str}. Установлено значение NULL")
    return None


def import_users():
    print("Импорт пользователей...")
    df = pd.read_excel('C:\obuv_store_demo\\resources\\user_import.xlsx')

    conn = get_connection()
    cur = conn.cursor()

    role_mapping = {
        'Администратор': 'admin',
        'Менеджер': 'manager',
        'Авторизированный клиент': 'client'
    }

    inserted = 0
    skipped = 0

    for _, row in df.iterrows():
        role_ru = row['Роль сотрудника']
        role = role_mapping.get(role_ru)
        if not role:
            warnings.warn(f"Неизвестная роль: {role_ru}. Пропускаем пользователя {row['ФИО']}")
            skipped += 1
            continue

        full_name = str(row['ФИО']).strip()
        login = str(row['Логин']).strip()
        password = str(row['Пароль']).strip()

        if not all([full_name, login, password]):
            warnings.warn(f"Пропущены обязательные поля у пользователя: {full_name}")
            skipped += 1
            continue

        try:
            cur.execute("""
                INSERT INTO users (role, full_name, login, password)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (login) DO UPDATE 
                SET role = EXCLUDED.role,
                    full_name = EXCLUDED.full_name,
                    password = EXCLUDED.password
            """, (role, full_name, login, password))
            inserted += 1
        except Exception as e:
            warnings.warn(f"Ошибка при вставке пользователя {login}: {e}")
            skipped += 1
            continue

    conn.commit()
    cur.close()
    conn.close()
    print(f"Пользователи: {inserted} вставлено, {skipped} пропущено")


def import_pickup_points():
    print("Импорт пунктов выдачи...")

    print(f"Чтение файла: resources/Пункты выдачи_import.xlsx")

    try:
        df = pd.read_excel('C:\obuv_store_demo\\resources\Пункты выдачи_import.xlsx', header=None)
        print(f"Считано строк: {len(df)}")

        print("Первые 5 адресов:")
        for i in range(min(5, len(df))):
            print(f"  Строка {i + 1}: {df.iloc[i, 0]}")
    except Exception as e:
        print(f"Ошибка при чтении файла: {e}")
        return

    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    skipped = 0

    for index, row in df.iterrows():
        address = str(row[0]).strip()

        if not address or address.lower() == 'nan':
            print(f"Строка {index + 1}: Пустой адрес, пропускаем")
            skipped += 1
            continue

        print(f"Обработка строки {index + 1}: {address[:50]}...")

        try:
            cur.execute("""
                INSERT INTO pickup_points (address)
                VALUES (%s)
                ON CONFLICT (address) DO NOTHING
            """, (address,))

            if cur.rowcount > 0:
                inserted += 1
                print(f"  -> Вставлен")
            else:
                print(f"  -> Уже существует, пропускаем")
        except Exception as e:
            print(f"  -> Ошибка: {e}")
            skipped += 1
            continue

    conn.commit()
    cur.close()
    conn.close()
    print(f"Пункты выдачи: {inserted} вставлено, {skipped} пропущено")


def get_or_create_id(cur, table, name_column, name):
    if not name or pd.isna(name):
        return None

    name = str(name).strip()

    cur.execute(f"SELECT id FROM {table} WHERE {name_column} = %s", (name,))
    result = cur.fetchone()

    if result:
        return result[0]

    try:
        cur.execute(f"INSERT INTO {table} ({name_column}) VALUES (%s) RETURNING id", (name,))
        return cur.fetchone()[0]
    except Exception as e:
        warnings.warn(f"Ошибка при создании записи в {table}: {name}. Ошибка: {e}")
        return None


def import_catalog_data():
    print("Импорт справочных данных...")
    df = pd.read_excel('C:\obuv_store_demo\\resources\Tovar.xlsx')

    conn = get_connection()
    cur = conn.cursor()

    categories = df['Категория товара'].dropna().unique()
    manufacturers = df['Производитель'].dropna().unique()
    suppliers = df['Поставщик'].dropna().unique()

    for category in categories:
        get_or_create_id(cur, 'categories', 'name', category)

    for manufacturer in manufacturers:
        get_or_create_id(cur, 'manufacturers', 'name', manufacturer)

    for supplier in suppliers:
        get_or_create_id(cur, 'suppliers', 'name', supplier)

    conn.commit()
    cur.close()
    conn.close()
    print("Справочные данные импортированы")


def import_products():
    print("Импорт товаров...")
    df = pd.read_excel('C:\obuv_store_demo\\resources\Tovar.xlsx')

    conn = get_connection()
    cur = conn.cursor()

    inserted = 0
    updated = 0
    skipped = 0

    for _, row in df.iterrows():
        article = str(row['Артикул']).strip()
        name = str(row['Наименование товара']).strip()
        unit = str(row['Единица измерения']).strip()

        if not all([article, name, unit]):
            warnings.warn(f"Пропущены обязательные поля у товара: {article}")
            skipped += 1
            continue

        try:
            price = float(row['Цена'])
            if price < 0:
                warnings.warn(f"Отрицательная цена у товара {article}. Установлено 0.")
                price = 0
        except (ValueError, TypeError):
            warnings.warn(f"Некорректная цена у товара {article}. Установлено 0.")
            price = 0

        discount = safe_int(row['Действующая скидка'], 0)
        if discount < 0 or discount > 100:
            warnings.warn(f"Некорректная скидка у товара {article}. Установлено 0.")
            discount = 0

        quantity = safe_int(row['Кол-во на складе'], 0)
        if quantity < 0:
            quantity = 0

        description = str(row['Описание товара']).strip() if not pd.isna(row['Описание товара']) else None

        photo_path = None
        if not pd.isna(row['Фото']):
            photo_name = str(row['Фото']).strip()
            if photo_name:
                photo_path = f"images/product_images/{photo_name}"

        category_id = get_or_create_id(cur, 'categories', 'name', row['Категория товара'])
        manufacturer_id = get_or_create_id(cur, 'manufacturers', 'name', row['Производитель'])
        supplier_id = get_or_create_id(cur, 'suppliers', 'name', row['Поставщик'])

        if not all([category_id, manufacturer_id, supplier_id]):
            warnings.warn(f"Не удалось найти связанные данные для товара {article}. Пропускаем.")
            skipped += 1
            continue

        try:
            cur.execute("""
                INSERT INTO products 
                (article, name, unit, price, discount, quantity, description, photo_path, 
                 category_id, manufacturer_id, supplier_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (article) DO UPDATE 
                SET name = EXCLUDED.name,
                    unit = EXCLUDED.unit,
                    price = EXCLUDED.price,
                    discount = EXCLUDED.discount,
                    quantity = EXCLUDED.quantity,
                    description = EXCLUDED.description,
                    photo_path = EXCLUDED.photo_path,
                    category_id = EXCLUDED.category_id,
                    manufacturer_id = EXCLUDED.manufacturer_id,
                    supplier_id = EXCLUDED.supplier_id
            """, (article, name, unit, price, discount, quantity, description, photo_path,
                  category_id, manufacturer_id, supplier_id))

            if cur.rowcount == 1:
                inserted += 1
            else:
                updated += 1

        except Exception as e:
            warnings.warn(f"Ошибка при вставке товара {article}: {e}")
            skipped += 1
            continue

    conn.commit()
    cur.close()
    conn.close()
    print(f"Товары: {inserted} вставлено, {updated} обновлено, {skipped} пропущено")


def parse_order_items(items_str):
    if pd.isna(items_str):
        return []

    items = []
    parts = [x.strip() for x in str(items_str).split(',')]

    i = 0
    while i < len(parts) - 1:
        article = parts[i]
        try:
            quantity = int(float(parts[i + 1]))
            if quantity > 0:
                items.append((article, quantity))
        except (ValueError, IndexError):
            pass
        i += 2

    return items


def import_orders():
    print("Импорт заказов...")
    df = pd.read_excel('C:\obuv_store_demo\\resources\Заказ_import.xlsx')

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, address FROM pickup_points")
    pickup_points_db = cur.fetchall()
    try:
        df_points = pd.read_excel('C:\obuv_store_demo\\resources\Пункты выдачи_import.xlsx', header=None)
        address_to_id = {}

        for point_id, address in pickup_points_db:
            address_to_id[address.strip()] = point_id

        row_num_to_address = {}
        for idx, row in df_points.iterrows():
            address = str(row[0]).strip()
            if address and address.lower() != 'nan':
                row_num_to_address[idx + 1] = address

    except Exception as e:
        print(f"Ошибка при чтении файла пунктов выдачи: {e}")
        cur.close()
        conn.close()
        return

    orders_inserted = 0
    orders_skipped = 0
    items_inserted = 0

    for _, row in df.iterrows():
        order_number = safe_int(row['Номер заказа'])
        if not order_number:
            print(f"Пропущен заказ без номера")
            orders_skipped += 1
            continue

        print(f"Обработка заказа №{order_number}...")

        try:
            cur.execute("SAVEPOINT sp_order")

            items_str = row['Артикул заказа']
            items = parse_order_items(items_str)

            if not items:
                print(f"  Заказ {order_number} не содержит позиций")
                cur.execute("ROLLBACK TO SAVEPOINT sp_order")
                orders_skipped += 1
                continue

            valid_items = []
            for article, quantity in items:
                cur.execute("SELECT article FROM products WHERE article = %s", (article,))
                if not cur.fetchone():
                    print(f"  Товар {article} не найден в БД")
                    cur.execute("ROLLBACK TO SAVEPOINT sp_order")
                    orders_skipped += 1
                    break
                valid_items.append((article, quantity))
            else:
                order_date = safe_date(row['Дата заказа'])
                delivery_date = safe_date(row['Дата доставки'])
                pickup_num = safe_int(row['Адрес пункта выдачи'])
                if not pickup_num or pickup_num not in row_num_to_address:
                    print(f"  Неверный номер пункта выдачи: {pickup_num}")
                    cur.execute("ROLLBACK TO SAVEPOINT sp_order")
                    orders_skipped += 1
                    continue

                address = row_num_to_address[pickup_num]
                pickup_point_id = address_to_id.get(address)

                if not pickup_point_id:
                    print(f"  Не найден ID для адреса: {address}")
                    cur.execute("ROLLBACK TO SAVEPOINT sp_order")
                    orders_skipped += 1
                    continue

                client_name = str(row['ФИО авторизированного клиента']).strip()
                client_id = None
                if client_name:
                    cur.execute("SELECT id FROM users WHERE full_name = %s", (client_name,))
                    result = cur.fetchone()
                    if result:
                        client_id = result[0]
                    else:
                        print(f"  Клиент не найден: {client_name}, заказ будет без клиента")

                code = str(row['Код для получения']).strip()
                status_ru = str(row['Статус заказа']).strip()

                status_map = {'Новый': 'Новый', 'Завершен': 'Завершен'}
                status = status_map.get(status_ru, 'Новый')

                cur.execute("""
                    INSERT INTO orders 
                    (id, order_date, delivery_date, pickup_point_id, client_id, code, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE 
                    SET order_date = EXCLUDED.order_date,
                        delivery_date = EXCLUDED.delivery_date,
                        pickup_point_id = EXCLUDED.pickup_point_id,
                        client_id = EXCLUDED.client_id,
                        code = EXCLUDED.code,
                        status = EXCLUDED.status
                """, (order_number, order_date, delivery_date, pickup_point_id, client_id, code, status))

                for article, quantity in valid_items:
                    cur.execute("""
                        INSERT INTO order_items (order_id, product_article, quantity)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (order_id, product_article) DO UPDATE 
                        SET quantity = EXCLUDED.quantity
                    """, (order_number, article, quantity))
                    items_inserted += 1

                orders_inserted += 1
                print(f"  Заказ {order_number} успешно добавлен")

        except Exception as e:
            print(f"  Ошибка при обработке заказа {order_number}: {e}")
            try:
                cur.execute("ROLLBACK TO SAVEPOINT sp_order")
            except:
                pass
            orders_skipped += 1
            continue

    conn.commit()
    cur.close()
    conn.close()
    print(f"Заказы: {orders_inserted} вставлено, {orders_skipped} пропущено")
    print(f"Позиции заказов: {items_inserted} вставлено")


def update_sequences():
    print("Обновление последовательностей...")
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("SELECT MAX(id) FROM orders")
        max_id = cur.fetchone()[0]
        if max_id:
            cur.execute(f"SELECT setval('orders_id_seq', {max_id})")
            print(f"Sequence для orders обновлен до {max_id}")

        conn.commit()
    except Exception as e:
        print(f"Ошибка обновления последовательностей: {e}")
    finally:
        cur.close()
        conn.close()

def main():
    print("=" * 50)
    print("НАЧАЛО ИМПОРТА ДАННЫХ")
    print("=" * 50)

    try:
        required_files = [
            'C:\obuv_store_demo\\resources\\user_import.xlsx',
            'C:\obuv_store_demo\\resources\Пункты выдачи_import.xlsx',
            'C:\obuv_store_demo\\resources\Tovar.xlsx',
            'C:\obuv_store_demo\\resources\Заказ_import.xlsx'
        ]

        for file in required_files:
            if not os.path.exists(file):
                raise FileNotFoundError(f"Файл {file} не найден")

        import_users()
        import_pickup_points()
        import_catalog_data()
        import_products()
        import_orders()

        update_sequences()

        print("=" * 50)
        print("ИМПОРТ ДАННЫХ УСПЕШНО ЗАВЕРШЕН")
        print("=" * 50)

    except Exception as e:
        print(f"КРИТИЧЕСКАЯ ОШИБКА: {e}")
        print("Импорт данных прерван")

if __name__ == "__main__":
    main()