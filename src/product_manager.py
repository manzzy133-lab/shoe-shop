import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QScrollArea, QMessageBox
from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QPixmap, QIcon, QImage, QPainter
from forms.products_view import Ui_ProductsView
from forms.product_card import Ui_ProductCard
from forms.product_edit import Ui_ProductEditWindow
from src.models import DatabaseManager
from src.utils import BASE_DIR, COLORS, format_price, PLACEHOLDER_PATH, PRODUCT_IMAGES_DIR, show_message
from database.connection import get_connection
from PIL import Image


class ProductCardWidget(QWidget):
    clicked = pyqtSignal(str)

    def __init__(self, product_data, user_role='guest'):
        super().__init__()
        self.ui = Ui_ProductCard()
        self.ui.setupUi(self)
        self.product_data = product_data
        self.user_role = user_role

        self.load_product_data()
        self.setup_styles()

    def load_product_data(self):
        """Загрузка данных товара в карточку"""
        # Устанавливаем текст
        self.ui.label_category.setText(self.product_data['category'])
        self.ui.label_name.setText(self.product_data['name'])
        self.ui.label_description.setText(self.product_data['description'] or "Описание отсутствует")
        self.ui.label_manufacturer_value.setText(self.product_data['manufacturer'])
        self.ui.label_supplier_value.setText(self.product_data['supplier'])
        self.ui.label_unit_value.setText(self.product_data['unit'])
        self.ui.label_quantity_value.setText(str(self.product_data['quantity']))

        price_text = format_price(self.product_data['price'], self.product_data['discount'])
        self.ui.label_price_value.setText(price_text)

        discount = self.product_data['discount']
        self.ui.label_discount.setText(f"{discount}%")

        self.load_image()

    def load_image(self):
        """Загрузка изображения товара"""
        photo_path = self.product_data.get('photo_path')
        if photo_path:
            photo_path = os.path.join(BASE_DIR, photo_path)
        if photo_path and os.path.isfile(photo_path):
            pixmap = QPixmap(photo_path)
        else:
            pixmap = QPixmap(PLACEHOLDER_PATH)

        if not pixmap.isNull():
            pixmap = pixmap.scaled(130, 130, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.ui.label_photo.setPixmap(pixmap)

    def setup_styles(self):
        """Настройка стилей в зависимости от условий"""
        discount = self.product_data['discount']
        quantity = self.product_data['quantity']

        if discount > 15:
            discount_style = f"""
                background-color: #2E8B57;
                border-radius: 50px;
                font-size: 16pt;
                font-weight: bold;
                color: black;
            """
        elif discount > 0:
            discount_style = f"""
                background-color: #00FA9A;
                border-radius: 50px;
                font-size: 16pt;
                font-weight: bold;
                color: black;
            """
        else:
            discount_style = f"""
                background-color: #7FFF00;
                border-radius: 50px;
                font-size: 16pt;
                font-weight: bold;
                color: black;
            """

        if quantity == 0:
            quantity_style = """
                color: #87CEEB;
                font-size: 10pt;
                font-weight: bold;
            """
            self.ui.label_quantity.setStyleSheet(quantity_style)  # "Количество на складе:"
            self.ui.label_quantity_value.setStyleSheet(quantity_style)  # само число
        else:
            # Иначе возвращаем обычный черный цвет
            default_style = """
                color: black;
                font-size: 10pt;
            """
            self.ui.label_quantity.setStyleSheet(default_style)
            self.ui.label_quantity_value.setStyleSheet(default_style)

        self.ui.label_discount.setStyleSheet(discount_style)

    def mousePressEvent(self, event):
        if self.user_role == 'admin':
            self.clicked.emit(self.product_data['article'])
        super().mousePressEvent(event)


class ProductsViewWidget(QWidget):
    """Виджет просмотра товаров"""
    back_clicked = pyqtSignal()
    add_product_clicked = pyqtSignal()
    edit_product_clicked = pyqtSignal(str)

    def __init__(self, user):
        super().__init__()
        self.ui = Ui_ProductsView()
        self.ui.setupUi(self)
        self.user = user
        self.current_sort = 'quantity_asc'

        self.setup_ui()
        self.load_products()
        self.connect_signals()

    def setup_ui(self):
        self.ui.pushButton_add_product.setVisible(self.user.role == 'admin')

        is_manager_or_admin = self.user.role in ['manager', 'admin']
        self.ui.lineEdit_search.setVisible(is_manager_or_admin)
        self.ui.label_search.setVisible(is_manager_or_admin)
        self.ui.comboBox_supplier.setVisible(is_manager_or_admin)
        self.ui.label_supplier.setVisible(is_manager_or_admin)
        self.ui.pushButton_sort.setVisible(is_manager_or_admin)

        if is_manager_or_admin:
            suppliers = DatabaseManager.get_suppliers()
            self.ui.comboBox_supplier.addItems(suppliers)
            self.ui.pushButton_sort.setText("Сорт. по количеству ▼")

    def load_products(self):
        layout = self.ui.productsLayout
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        search = self.ui.lineEdit_search.text().strip() if hasattr(self.ui, 'lineEdit_search') else ''
        supplier = self.ui.comboBox_supplier.currentText() if hasattr(self.ui,
                                                                      'comboBox_supplier') else 'Все поставщики'
        products = DatabaseManager.get_products(search, supplier, self.current_sort)

        if not products:
            label = QLabel("Товары не найдены")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("font-size: 14pt; color: black;")
            layout.addWidget(label)
            return

        for product in products:
            card = ProductCardWidget(product, self.user.role)
            if self.user.role == 'admin':
                card.clicked.connect(self.edit_product_clicked)
            layout.addWidget(card)

        layout.addStretch()

    def connect_signals(self):
        self.ui.pushButton_back.clicked.connect(self.back_clicked)
        self.ui.pushButton_add_product.clicked.connect(self.add_product_clicked)

        if hasattr(self.ui, 'lineEdit_search'):
            self.ui.lineEdit_search.textChanged.connect(self.on_filter_changed)

        if hasattr(self.ui, 'comboBox_supplier'):
            self.ui.comboBox_supplier.currentTextChanged.connect(self.on_filter_changed)

        if hasattr(self.ui, 'pushButton_sort'):
            self.ui.pushButton_sort.clicked.connect(self.toggle_sort)

    def on_filter_changed(self):
        self.load_products()

    def toggle_sort(self):
        if self.current_sort == 'quantity_asc':
            self.current_sort = 'quantity_desc'
            self.ui.pushButton_sort.setText("Сорт. по количеству ▲")
        else:
            self.current_sort = 'quantity_asc'
            self.ui.pushButton_sort.setText("Сорт. по количеству ▼")
        self.load_products()


class ProductEditWindow(QWidget):
    product_saved = pyqtSignal()

    def __init__(self, article=None, parent=None):
        super().__init__(parent)
        self.ui = Ui_ProductEditWindow()
        self.ui.setupUi(self)

        self.article = article
        self.photo_changed = False
        self.current_photo_path = None

        self.setup_ui()
        self.connect_signals()

        if article:
            self.load_product_data()
            self.setWindowTitle(f"Редактирование товара")
            self.ui.pushButton_delete.setVisible(True)
        else:
            self.setWindowTitle("Добавление товара")
            self.ui.pushButton_delete.setVisible(False)

    def setup_ui(self):
        self.ui.doubleSpinBox_price.setMinimum(0)
        self.ui.spinBox_discount.setRange(0, 100)
        self.ui.spinBox_quantity.setMinimum(0)

        self.load_categories_and_manufacturers()

    def load_categories_and_manufacturers(self):
        conn = get_connection()
        cur = conn.cursor()

        try:
            cur.execute("SELECT name FROM categories ORDER BY name")
            categories = [row[0] for row in cur.fetchall()]
            self.ui.comboBox_category.addItems(categories)

            cur.execute("SELECT name FROM manufacturers ORDER BY name")
            manufacturers = [row[0] for row in cur.fetchall()]
            self.ui.comboBox_manufacturer.addItems(manufacturers)
        except Exception as e:
            print(f"Ошибка загрузки данных: {e}")
        finally:
            cur.close()
            conn.close()

    def load_product_data(self):
        product = DatabaseManager.get_product_by_article(self.article)
        if not product:
            show_message(self, "Ошибка", "Товар не найден", QMessageBox.Critical)
            self.close()
            return

        self.ui.lineEdit_article.setText(product['article'])
        self.ui.lineEdit_name.setText(product['name'])
        self.ui.lineEdit_unit.setText(product['unit'])
        self.ui.doubleSpinBox_price.setValue(float(product['price']))
        self.ui.spinBox_discount.setValue(product['discount'])
        self.ui.spinBox_quantity.setValue(product['quantity'])
        self.ui.textEdit_description.setText(product['description'] or "")
        self.ui.lineEdit_supplier.setText(product['supplier'])

        category_index = self.ui.comboBox_category.findText(product['category'])
        if category_index >= 0:
            self.ui.comboBox_category.setCurrentIndex(category_index)

        manufacturer_index = self.ui.comboBox_manufacturer.findText(product['manufacturer'])
        if manufacturer_index >= 0:
            self.ui.comboBox_manufacturer.setCurrentIndex(manufacturer_index)

        self.current_photo_path = product.get('photo_path')
        preview_path = self.current_photo_path
        if preview_path:
            preview_path = os.path.join(BASE_DIR, preview_path)
        if preview_path and os.path.isfile(preview_path):
            pixmap = QPixmap(preview_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(300, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.ui.label_photo.setPixmap(pixmap)
                self.ui.label_photo.setText("")

        self.setWindowTitle(f"Редактирование: {product['name']}")

    def connect_signals(self):
        """Подключение сигналов"""
        self.ui.pushButton_load_image.clicked.connect(self.load_image)
        self.ui.pushButton_clear_image.clicked.connect(self.clear_image)
        self.ui.pushButton_cancel.clicked.connect(self.close)
        self.ui.pushButton_save.clicked.connect(self.save_product)
        self.ui.pushButton_delete.clicked.connect(self.delete_product)

    def load_image(self):
        from PyQt5.QtWidgets import QFileDialog

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif)"
        )

        if file_path:
            try:
                img = Image.open(file_path)
                img = img.resize((300, 200), Image.Resampling.LANCZOS)

                import uuid
                filename = f"{uuid.uuid4().hex}.jpg"
                new_path = os.path.join(PRODUCT_IMAGES_DIR, filename)

                if self.current_photo_path and os.path.exists(self.current_photo_path):
                    try:
                        os.remove(self.current_photo_path)
                    except:
                        pass

                img.save(new_path, "JPEG")
                self.current_photo_path = new_path
                self.photo_changed = True

                pixmap = QPixmap(new_path)
                pixmap = pixmap.scaled(300, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.ui.label_photo.setPixmap(pixmap)
                self.ui.label_photo.setText("")

            except Exception as e:
                show_message(self, "Ошибка", f"Не удалось загрузить изображение: {str(e)}", QMessageBox.Critical)

    def clear_image(self):
        if self.current_photo_path and os.path.exists(self.current_photo_path):
            try:
                os.remove(self.current_photo_path)
            except:
                pass

        self.current_photo_path = None
        self.photo_changed = True
        self.ui.label_photo.setText("Изображение товара")
        self.ui.label_photo.setPixmap(QPixmap())

    def validate_data(self):
        errors = []

        if not self.ui.lineEdit_name.text().strip():
            errors.append("Введите наименование товара")

        if not self.ui.lineEdit_unit.text().strip():
            errors.append("Введите единицу измерения")

        if not self.ui.lineEdit_supplier.text().strip():
            errors.append("Введите поставщика")

        if self.ui.doubleSpinBox_price.value() <= 0:
            errors.append("Цена должна быть больше 0")

        if self.ui.comboBox_category.currentIndex() < 0:
            errors.append("Выберите категорию")

        if self.ui.comboBox_manufacturer.currentIndex() < 0:
            errors.append("Выберите производителя")

        if errors:
            show_message(self, "Ошибка", "\n".join(errors), QMessageBox.Critical)
            return False

        return True

    def save_product(self):
        if not self.validate_data():
            return

        product_data = {
            'name': self.ui.lineEdit_name.text().strip(),
            'unit': self.ui.lineEdit_unit.text().strip(),
            'price': self.ui.doubleSpinBox_price.value(),
            'discount': self.ui.spinBox_discount.value(),
            'quantity': self.ui.spinBox_quantity.value(),
            'description': self.ui.textEdit_description.toPlainText().strip(),
            'supplier': self.ui.lineEdit_supplier.text().strip(),
            'category': self.ui.comboBox_category.currentText(),
            'manufacturer': self.ui.comboBox_manufacturer.currentText()
        }

        if self.current_photo_path:
            product_data['photo_path'] = self.current_photo_path

        if self.article:
            if DatabaseManager.update_product(self.article, product_data):
                show_message(self, "Успех", "Товар успешно обновлен", QMessageBox.Information)
                self.product_saved.emit()
                self.close()
            else:
                show_message(self, "Ошибка", "Не удалось обновить товар", QMessageBox.Critical)
        else:
            article = DatabaseManager.add_product(product_data)
            if article:
                show_message(self, "Успех", f"Товар успешно добавлен", QMessageBox.Information)
                self.product_saved.emit()
                self.close()
            else:
                show_message(self, "Ошибка", "Не удалось добавить товар", QMessageBox.Critical)

    def delete_product(self):
        from PyQt5.QtWidgets import QMessageBox

        reply = QMessageBox.question(
            self, 'Подтверждение удаления',
            f'Вы уверены, что хотите удалить товар {self.article}?\n\n'
            f'Наименование: {self.ui.lineEdit_name.text()}',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            success, message = DatabaseManager.delete_product(self.article)
            if success:
                show_message(self, "Успех", message, QMessageBox.Information)
                self.product_saved.emit()
                self.close()
            else:
                show_message(self, "Ошибка", message, QMessageBox.Critical)