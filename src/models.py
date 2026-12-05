from database.connection import get_connection
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor


class User:
    def __init__(self, id, role, full_name, login):
        self.id = id
        self.role = role
        self.full_name = full_name
        self.login = login

    @property
    def can_view_products(self):
        return self.role in ['guest', 'client', 'manager', 'admin']

    @property
    def can_edit_products(self):
        return self.role == 'admin'

    @property
    def can_view_orders(self):
        return self.role in ['manager', 'admin']

    @property
    def can_edit_orders(self):
        return self.role == 'admin'


class DatabaseManager:

    @staticmethod
    def authenticate(login, password):
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            cur.execute("""
                SELECT id, role, full_name, login 
                FROM users 
                WHERE login = %s AND password = %s
            """, (login, password))
            result = cur.fetchone()

            if result:
                return User(
                    id=result['id'],
                    role=result['role'],
                    full_name=result['full_name'],
                    login=result['login']
                )
            return None
        except Exception as e:
            print(f"Ошибка аутентификации: {e}")
            return None
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def get_products(search='', supplier='Все поставщики', sort_by='quantity_asc'):
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            query = """
                SELECT 
                    p.article, p.name, p.unit, p.price, p.discount, p.quantity,
                    p.description, p.photo_path,
                    c.name as category, m.name as manufacturer, s.name as supplier
                FROM products p
                JOIN categories c ON p.category_id = c.id
                JOIN manufacturers m ON p.manufacturer_id = m.id
                JOIN suppliers s ON p.supplier_id = s.id
                WHERE 1=1
            """
            params = []

            if search:
                query += " AND (p.name ILIKE %s OR p.description ILIKE %s OR p.article ILIKE %s)"
                search_param = f"%{search}%"
                params.extend([search_param, search_param, search_param])

            if supplier and supplier != 'Все поставщики':
                query += " AND s.name = %s"
                params.append(supplier)

            if sort_by == 'quantity_asc':
                query += " ORDER BY p.quantity ASC"
            elif sort_by == 'quantity_desc':
                query += " ORDER BY p.quantity DESC"
            elif sort_by == 'price_asc':
                query += " ORDER BY p.price ASC"
            elif sort_by == 'price_desc':
                query += " ORDER BY p.price DESC"

            cur.execute(query, params)
            return cur.fetchall()
        except Exception as e:
            print(f"Ошибка получения товаров: {e}")
            return []
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def get_suppliers():
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT name FROM suppliers ORDER BY name")
            return ['Все поставщики'] + [row[0] for row in cur.fetchall()]
        except Exception as e:
            print(f"Ошибка получения поставщиков: {e}")
            return ['Все поставщики']
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def get_product_by_article(article):
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            cur.execute("""
                SELECT p.*, c.name as category, m.name as manufacturer, s.name as supplier
                FROM products p
                LEFT JOIN categories c ON p.category_id = c.id
                LEFT JOIN manufacturers m ON p.manufacturer_id = m.id
                LEFT JOIN suppliers s ON p.supplier_id = s.id
                WHERE p.article = %s
            """, (article,))
            return cur.fetchone()
        except Exception as e:
            print(f"Ошибка получения товара: {e}")
            return None
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def add_product(product_data):
        """Добавление нового товара"""
        conn = get_connection()
        cur = conn.cursor()

        try:
            # Получаем ID категории
            cur.execute("SELECT id FROM categories WHERE name = %s", (product_data['category'],))
            category_id = cur.fetchone()
            if not category_id:
                cur.execute("INSERT INTO categories (name) VALUES (%s) RETURNING id", (product_data['category'],))
                category_id = cur.fetchone()[0]
            else:
                category_id = category_id[0]

            # Получаем ID производителя
            cur.execute("SELECT id FROM manufacturers WHERE name = %s", (product_data['manufacturer'],))
            manufacturer_id = cur.fetchone()
            if not manufacturer_id:
                cur.execute("INSERT INTO manufacturers (name) VALUES (%s) RETURNING id",
                            (product_data['manufacturer'],))
                manufacturer_id = cur.fetchone()[0]
            else:
                manufacturer_id = manufacturer_id[0]

            # Получаем ID поставщика
            cur.execute("SELECT id FROM suppliers WHERE name = %s", (product_data['supplier'],))
            supplier_id = cur.fetchone()
            if not supplier_id:
                cur.execute("INSERT INTO suppliers (name) VALUES (%s) RETURNING id", (product_data['supplier'],))
                supplier_id = cur.fetchone()[0]
            else:
                supplier_id = supplier_id[0]

            # Генерируем новый артикул
            article = DatabaseManager.generate_new_article(cur)

            if not article:
                return None

            # Вставляем товар
            cur.execute("""
                INSERT INTO products 
                (article, name, unit, price, discount, quantity, description, photo_path,
                 category_id, manufacturer_id, supplier_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (article, product_data['name'], product_data['unit'], product_data['price'],
                  product_data['discount'], product_data['quantity'], product_data['description'],
                  product_data.get('photo_path'), category_id, manufacturer_id, supplier_id))

            conn.commit()
            return article
        except Exception as e:
            conn.rollback()
            print(f"Ошибка добавления товара: {e}")
            return None
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def generate_new_article(cur):
        for i in range(1, 10000):
            article = f"ART{i:04d}"
            cur.execute("SELECT COUNT(*) FROM products WHERE article = %s", (article,))
            if cur.fetchone()[0] == 0:
                return article
        return None

    @staticmethod
    def update_product(article, product_data):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("""
                UPDATE products 
                SET name = %s, unit = %s, price = %s, discount = %s, quantity = %s,
                    description = %s, photo_path = %s
                WHERE article = %s
            """, (product_data['name'], product_data['unit'], product_data['price'],
                  product_data['discount'], product_data['quantity'], product_data['description'],
                  product_data.get('photo_path'), article))

            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            print(f"Ошибка обновления товара: {e}")
            return False
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def delete_product(article):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT COUNT(*) FROM order_items WHERE product_article = %s", (article,))
            if cur.fetchone()[0] > 0:
                return False, "Товар присутствует в заказе, удаление невозможно"

            cur.execute("DELETE FROM products WHERE article = %s", (article,))
            conn.commit()
            return True, "Товар успешно удален"
        except Exception as e:
            conn.rollback()
            print(f"Ошибка удаления товара: {e}")
            return False, str(e)
        finally:
            cur.close()
            conn.close()

    @staticmethod
    @staticmethod
    def get_orders(search='', status='Все статусы', sort_by='date_desc'):
        conn = get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            query = """
                SELECT o.id, o.order_date, o.delivery_date, o.code, o.status,
                       pp.address as pickup_address, u.full_name as client_name,
                       string_agg(oi.product_article || ' (' || oi.quantity || ' шт.)', ', ') as items
                FROM orders o
                JOIN pickup_points pp ON o.pickup_point_id = pp.id
                LEFT JOIN users u ON o.client_id = u.id
                LEFT JOIN order_items oi ON o.id = oi.order_id
                WHERE 1=1
            """
            params = []

            if search:
                query += """ AND (
                    o.code ILIKE %s OR 
                    pp.address ILIKE %s OR 
                    u.full_name ILIKE %s OR
                    o.id::TEXT ILIKE %s OR
                    EXISTS (
                        SELECT 1 FROM order_items oi2 
                        WHERE oi2.order_id = o.id 
                        AND oi2.product_article ILIKE %s
                    )
                )"""
                search_param = f"%{search}%"
                params.extend([search_param, search_param, search_param, search_param, search_param])

            if status and status != 'Все статусы':
                query += " AND o.status = %s"
                params.append(status)

            query += " GROUP BY o.id, pp.address, u.full_name"

            if sort_by == 'date_asc':
                query += " ORDER BY o.order_date ASC"
            elif sort_by == 'date_desc':
                query += " ORDER BY o.order_date DESC"
            elif sort_by == 'id_asc':
                query += " ORDER BY o.id ASC"
            elif sort_by == 'id_desc':
                query += " ORDER BY o.id DESC"

            cur.execute(query, params)
            return cur.fetchall()
        except Exception as e:
            print(f"Ошибка получения заказов: {e}")
            return []
        finally:
            cur.close()
            conn.close()

    @staticmethod
    def get_pickup_points():
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT address FROM pickup_points ORDER BY address")
            return [row[0] for row in cur.fetchall()]
        except Exception as e:
            print(f"Ошибка получения пунктов выдачи: {e}")
            return []
        finally:
            cur.close()
            conn.close()