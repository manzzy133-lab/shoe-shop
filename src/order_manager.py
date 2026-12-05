import os
from datetime import datetime
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QListWidgetItem, QMessageBox
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap
from forms.orders_view import Ui_OrdersView
from forms.order_card import Ui_OrderCard
from forms.order_edit import Ui_OrderEditWindow
from src.models import DatabaseManager
from src.utils import COLORS, show_message
from database.connection import get_connection


class OrderCardWidget(QWidget):
    clicked = pyqtSignal(int)

    def __init__(self, order_data, user_role='manager'):
        super().__init__()
        self.ui = Ui_OrderCard()
        self.ui.setupUi(self)
        self.order_data = order_data
        self.user_role = user_role

        self.load_order_data()
        self.setup_styles()

    def load_order_data(self):
        # Номер заказа
        self.ui.label_order_number.setText(f"Заказ №{self.order_data['id']}")

        # Артикулы товаров
        items = self.order_data.get('items', [])
        if isinstance(items, str):
            items_list = items.split(', ')
        else:
            items_list = items
        items_text = ", ".join(items_list) if items_list else "Нет товаров"
        self.ui.label_articles.setText(
            f"Артикулы: {items_text[:50]}..." if len(items_text) > 50 else f"Артикулы: {items_text}")

        status = self.order_data['status']
        self.ui.label_status_value.setText(status)

        client_name = self.order_data.get('client_name', 'Не указан')
        self.ui.label_client_value.setText(client_name)

        pickup_address = self.order_data.get('pickup_address', 'Не указан')
        self.ui.label_pickup_point_value.setText(
            pickup_address[:50] + "..." if len(pickup_address) > 50 else pickup_address)

        order_date = self.order_data.get('order_date')
        if order_date:
            if isinstance(order_date, str):
                order_date_str = order_date[:10]  # Берем только дату
            else:
                order_date_str = order_date.strftime('%Y-%m-%d')
            self.ui.label_order_date_value.setText(order_date_str)
        else:
            self.ui.label_order_date_value.setText("Не указана")

        code = self.order_data.get('code', '')
        self.ui.label_code_value.setText(code)

        delivery_date = self.order_data.get('delivery_date')
        if delivery_date:
            if isinstance(delivery_date, str):
                delivery_date_str = delivery_date[:10]  # Берем только дату
            else:
                delivery_date_str = delivery_date.strftime('%Y-%m-%d')
            self.ui.label_delivery_date.setText(delivery_date_str)
        else:
            self.ui.label_delivery_date.setText("Не указана")

    def setup_styles(self):
        status = self.order_data['status']

        if status == 'Завершен':
            self.ui.frame_delivery.setStyleSheet(f"""
                background-color: #7FFF00;
                border-radius: 10px;
                color: black;
            """)
            self.ui.label_status_value.setStyleSheet("color: black; font-weight: bold;")
            self.ui.label_delivery_date.setStyleSheet("color: black; font-size: 16pt; font-weight: bold;")
        else:
            self.ui.frame_delivery.setStyleSheet(f"""
                background-color: #00FA9A;
                border-radius: 10px;
                color: black;
            """)
            self.ui.label_status_value.setStyleSheet("color: black; font-weight: bold;")
            self.ui.label_delivery_date.setStyleSheet("color: black; font-size: 16pt; font-weight: bold;")

    def mousePressEvent(self, event):
        if self.user_role == 'admin':
            self.clicked.emit(self.order_data['id'])
        super().mousePressEvent(event)


class OrdersViewWidget(QWidget):
    back_clicked = pyqtSignal()
    add_order_clicked = pyqtSignal()
    edit_order_clicked = pyqtSignal(int)  # ID заказа

    def __init__(self, user):
        super().__init__()
        self.ui = Ui_OrdersView()
        self.ui.setupUi(self)
        self.user = user
        self.current_sort = 'date_desc'

        self.setup_ui()
        self.load_orders()
        self.connect_signals()

    def setup_ui(self):
        self.ui.pushButton_add_order.setVisible(self.user.role == 'admin')

        self.ui.comboBox_status.addItems(['Все статусы', 'Новый', 'Завершен'])

        self.ui.pushButton_sort.setText("Сорт. по дате ▼")
        if self.user.role not in ['manager', 'admin']:
            self.hide()

    def load_orders(self):
        layout = self.ui.ordersLayout
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        search = self.ui.lineEdit_search.text().strip() if hasattr(self.ui, 'lineEdit_search') else ''
        status = self.ui.comboBox_status.currentText() if hasattr(self.ui, 'comboBox_status') else 'Все статусы'

        orders = DatabaseManager.get_orders(search, status, self.current_sort)

        if not orders:
            label = QLabel("Заказы не найдены")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("font-size: 14pt; color: black;")
            layout.addWidget(label)
            return

        for order in orders:
            card = OrderCardWidget(order, self.user.role)
            if self.user.role == 'admin':
                card.clicked.connect(self.edit_order_clicked)
            layout.addWidget(card)

        layout.addStretch()

    def connect_signals(self):
        self.ui.pushButton_back.clicked.connect(self.back_clicked)
        self.ui.pushButton_add_order.clicked.connect(self.add_order_clicked)

        if hasattr(self.ui, 'lineEdit_search'):
            self.ui.lineEdit_search.textChanged.connect(self.on_filter_changed)

        if hasattr(self.ui, 'comboBox_status'):
            self.ui.comboBox_status.currentTextChanged.connect(self.on_filter_changed)

        if hasattr(self.ui, 'pushButton_sort'):
            self.ui.pushButton_sort.clicked.connect(self.toggle_sort)

    def on_filter_changed(self):
        self.load_orders()

    def toggle_sort(self):
        if self.current_sort == 'date_asc':
            self.current_sort = 'date_desc'
            self.ui.pushButton_sort.setText("Сорт. по дате ▼")
        else:
            self.current_sort = 'date_asc'
            self.ui.pushButton_sort.setText("Сорт. по дате ▲")
        self.load_orders()


class OrderEditWindow(QWidget):
    order_saved = pyqtSignal()

    def __init__(self, order_id=None, parent=None):
        super().__init__(parent)
        self.ui = Ui_OrderEditWindow()
        self.ui.setupUi(self)

        self.order_id = order_id
        self.order_items = []

        self.setup_ui()
        self.connect_signals()

        if order_id:
            self.load_order_data()
            self.setWindowTitle(f"Редактирование заказа №{order_id}")
            self.ui.pushButton_delete.setVisible(True)
        else:
            self.setWindowTitle("Добавление заказа")
            self.ui.pushButton_delete.setVisible(False)

    def setup_ui(self):
        pickup_points = DatabaseManager.get_pickup_points()
        self.ui.comboBox_pickup_point.addItems(pickup_points)

        self.load_clients()

        self.load_products_for_order()

        self.ui.comboBox_status.addItems(['Новый', 'Завершен'])

        self.ui.dateTimeEdit_order_date.setDateTime(datetime.now())
        self.ui.dateTimeEdit_delivery_date.setDateTime(datetime.now())

    def load_clients(self):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT id, full_name FROM users WHERE role = 'client' ORDER BY full_name")
            clients = cur.fetchall()

            self.ui.comboBox_client.clear()
            self.ui.comboBox_client.addItem("Не выбран", None)

            for client_id, full_name in clients:
                self.ui.comboBox_client.addItem(full_name, client_id)
        except Exception as e:
            print(f"Ошибка загрузки клиентов: {e}")
        finally:
            cur.close()
            conn.close()

    def load_products_for_order(self):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT article, name FROM products WHERE quantity > 0 ORDER BY name")
            products = cur.fetchall()

            self.ui.comboBox_product.clear()

            for article, name in products:
                self.ui.comboBox_product.addItem(f"{article} - {name}", article)
        except Exception as e:
            print(f"Ошибка загрузки товаров: {e}")
        finally:
            cur.close()
            conn.close()

    def load_order_data(self):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("""
                SELECT order_date, delivery_date, pickup_point_id, client_id, code, status
                FROM orders WHERE id = %s
            """, (self.order_id,))
            order = cur.fetchone()

            if not order:
                show_message(self, "Ошибка", "Заказ не найден", QMessageBox.Critical)
                self.close()
                return

            order_date, delivery_date, pickup_point_id, client_id, code, status = order

            if order_date:
                self.ui.dateTimeEdit_order_date.setDateTime(order_date)
            if delivery_date:
                self.ui.dateTimeEdit_delivery_date.setDateTime(delivery_date)

            cur.execute("SELECT address FROM pickup_points WHERE id = %s", (pickup_point_id,))
            pickup_address = cur.fetchone()
            if pickup_address:
                index = self.ui.comboBox_pickup_point.findText(pickup_address[0])
                if index >= 0:
                    self.ui.comboBox_pickup_point.setCurrentIndex(index)

            if client_id:
                cur.execute("SELECT full_name FROM users WHERE id = %s", (client_id,))
                client_name = cur.fetchone()
                if client_name:
                    index = self.ui.comboBox_client.findText(client_name[0])
                    if index >= 0:
                        self.ui.comboBox_client.setCurrentIndex(index)

            self.ui.lineEdit_code.setText(str(code))
            index = self.ui.comboBox_status.findText(status)
            if index >= 0:
                self.ui.comboBox_status.setCurrentIndex(index)

            cur.execute("""
                SELECT oi.product_article, oi.quantity, p.name
                FROM order_items oi
                JOIN products p ON oi.product_article = p.article
                WHERE oi.order_id = %s
            """, (self.order_id,))
            items = cur.fetchall()

            self.order_items = []
            self.ui.listWidget_products.clear()

            for article, quantity, name in items:
                self.order_items.append((article, quantity))
                item_text = f"{article} - {name} - {quantity} шт."
                item = QListWidgetItem(item_text)
                item.setData(Qt.UserRole, (article, quantity))
                self.ui.listWidget_products.addItem(item)

        except Exception as e:
            print(f"Ошибка загрузки данных заказа: {e}")
            show_message(self, "Ошибка", f"Не удалось загрузить данные заказа: {str(e)}", QMessageBox.Critical)
        finally:
            cur.close()
            conn.close()

    def connect_signals(self):
        self.ui.pushButton_cancel.clicked.connect(self.close)
        self.ui.pushButton_save.clicked.connect(self.save_order)
        self.ui.pushButton_delete.clicked.connect(self.delete_order)
        self.ui.pushButton_add_product.clicked.connect(self.add_product_to_order)
        self.ui.pushButton_remove_product.clicked.connect(self.remove_product_from_order)

    def add_product_to_order(self):
        if self.ui.comboBox_product.currentIndex() < 0:
            show_message(self, "Ошибка", "Выберите товар", QMessageBox.Critical)
            return

        product_text = self.ui.comboBox_product.currentText()
        article = self.ui.comboBox_product.currentData()
        quantity = self.ui.spinBox_quantity.value()

        if quantity <= 0:
            show_message(self, "Ошибка", "Количество должно быть больше 0", QMessageBox.Critical)
            return

        for item_article, item_qty in self.order_items:
            if item_article == article:
                show_message(self, "Ошибка", "Этот товар уже добавлен в заказ", QMessageBox.Critical)
                return

        self.order_items.append((article, quantity))

        item_text = f"{product_text} - {quantity} шт."
        item = QListWidgetItem(item_text)
        item.setData(Qt.UserRole, (article, quantity))
        self.ui.listWidget_products.addItem(item)

    def remove_product_from_order(self):
        current_row = self.ui.listWidget_products.currentRow()
        if current_row >= 0:
            self.ui.listWidget_products.takeItem(current_row)
            if current_row < len(self.order_items):
                self.order_items.pop(current_row)

    def validate_data(self):
        errors = []

        if not self.ui.comboBox_pickup_point.currentText():
            errors.append("Выберите пункт выдачи")

        if not self.ui.lineEdit_code.text().strip():
            errors.append("Введите код получения")

        if not self.order_items:
            errors.append("Добавьте хотя бы один товар в заказ")

        if errors:
            show_message(self, "Ошибка", "\n".join(errors), QMessageBox.Critical)
            return False

        return True

    def save_order(self):
        if not self.validate_data():
            return

        conn = get_connection()
        cur = conn.cursor()

        try:
            pickup_point = self.ui.comboBox_pickup_point.currentText()
            cur.execute("SELECT id FROM pickup_points WHERE address = %s", (pickup_point,))
            pickup_result = cur.fetchone()

            if not pickup_result:
                show_message(self, "Ошибка", "Выбранный пункт выдачи не найден", QMessageBox.Critical)
                return

            pickup_point_id = pickup_result[0]

            client_id = self.ui.comboBox_client.currentData()

            order_date = self.ui.dateTimeEdit_order_date.dateTime().toString('yyyy-MM-dd HH:mm:ss')
            delivery_date = self.ui.dateTimeEdit_delivery_date.dateTime().toString('yyyy-MM-dd HH:mm:ss')
            code = self.ui.lineEdit_code.text().strip()
            status = self.ui.comboBox_status.currentText()

            if self.order_id:
                cur.execute("""
                    UPDATE orders 
                    SET order_date = %s, delivery_date = %s, pickup_point_id = %s,
                        client_id = %s, code = %s, status = %s
                    WHERE id = %s
                """, (order_date, delivery_date, pickup_point_id, client_id, code, status, self.order_id))

                cur.execute("DELETE FROM order_items WHERE order_id = %s", (self.order_id,))
            else:
                cur.execute("""
                    INSERT INTO orders 
                    (id, order_date, delivery_date, pickup_point_id, client_id, code, status)
                    VALUES (DEFAULT, %s, %s, %s, %s, %s, %s) RETURNING id
                """, (order_date, delivery_date, pickup_point_id, client_id, code, status))

                self.order_id = cur.fetchone()[0]

            for article, quantity in self.order_items:
                cur.execute("""
                    INSERT INTO order_items (order_id, product_article, quantity)
                    VALUES (%s, %s, %s)
                """, (self.order_id, article, quantity))

            conn.commit()
            show_message(self, "Успех", f"Заказ №{self.order_id} успешно сохранен", QMessageBox.Information)
            self.order_saved.emit()
            self.close()

        except Exception as e:
            conn.rollback()
            print(f"Ошибка сохранения заказа: {e}")

            error_msg = str(e)
            if "повторяющееся значение ключа" in error_msg:
                error_msg += "\n\nРешение: обновите последовательность в БД командой:\n"
                error_msg += "SELECT setval('orders_id_seq', (SELECT MAX(id) FROM orders));"

            show_message(self, "Ошибка", f"Не удалось сохранить заказ: {error_msg}", QMessageBox.Critical)
        finally:
            cur.close()
            conn.close()

    def delete_order(self):
        from PyQt5.QtWidgets import QMessageBox

        reply = QMessageBox.question(
            self, 'Подтверждение удаления',
            f'Вы уверены, что хотите удалить заказ №{self.order_id}?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            conn = get_connection()
            cur = conn.cursor()

            try:
                cur.execute("DELETE FROM order_items WHERE order_id = %s", (self.order_id,))
                cur.execute("DELETE FROM orders WHERE id = %s", (self.order_id,))
                conn.commit()

                show_message(self, "Успех", f"Заказ №{self.order_id} успешно удален", QMessageBox.Information)
                self.order_saved.emit()
                self.close()
            except Exception as e:
                conn.rollback()
                show_message(self, "Ошибка", f"Не удалось удалить заказ: {str(e)}", QMessageBox.Critical)
            finally:
                cur.close()
                conn.close()