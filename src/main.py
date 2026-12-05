import sys
import os
from PyQt5.QtWidgets import QApplication, QWidget, QStackedWidget, QMessageBox
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap
from forms.main_window import Ui_MainWindow
from src.auth import LoginWindow
from src.product_manager import ProductsViewWidget, ProductEditWindow
from src.order_manager import OrdersViewWidget, OrderEditWindow
from src.utils import ensure_dirs, LOGO_PATH, ICON_PATH, show_message


class MainWindow(QWidget, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)

        self.current_user = None
        self.products_view = None
        self.orders_view = None

        self.setup_ui()
        self.connect_signals()
        self.show_login()

    def setup_ui(self):
        self.setWindowTitle("ООО «Обувь» - Магазин обуви")

        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))

        if os.path.exists(LOGO_PATH):
            pixmap = QPixmap(LOGO_PATH)
            self.label_logo.setPixmap(pixmap.scaled(150, 75, Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self.stackedWidget.setCurrentIndex(0)

    def connect_signals(self):
        self.pushButton_logout.clicked.connect(self.logout)
        self.pushButton_products.clicked.connect(self.show_products)
        self.pushButton_orders.clicked.connect(self.show_orders)

    def show_login(self):
        self.login_window = LoginWindow()
        self.login_window.login_success.connect(self.on_login_success)
        self.login_window.guest_login.connect(self.on_guest_login)
        self.login_window.show()

    def on_login_success(self, user):
        self.current_user = user
        self.update_user_info()
        self.login_window.close()
        self.show()

    def on_guest_login(self):
        from src.models import User
        self.current_user = User(id=None, role='guest', full_name='Гость', login='')
        self.update_user_info()
        self.login_window.close()
        self.show()

    def update_user_info(self):
        self.label_user_info.setText(f"ФИО: {self.current_user.full_name}")

        self.pushButton_orders.setVisible(self.current_user.can_view_orders)

        self.stackedWidget.setCurrentIndex(0)

    def show_products(self):
        if self.products_view is None:
            self.products_view = ProductsViewWidget(self.current_user)
            self.products_view.back_clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
            self.products_view.add_product_clicked.connect(self.add_product)
            self.products_view.edit_product_clicked.connect(self.edit_product)

            self.stackedWidget.addWidget(self.products_view)

        self.stackedWidget.setCurrentWidget(self.products_view)
        self.products_view.load_products()

    def show_orders(self):
        if self.orders_view is None:
            self.orders_view = OrdersViewWidget(self.current_user)
            self.orders_view.back_clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
            self.orders_view.add_order_clicked.connect(self.add_order)
            self.orders_view.edit_order_clicked.connect(self.edit_order)

            self.stackedWidget.addWidget(self.orders_view)

        self.stackedWidget.setCurrentWidget(self.orders_view)
        self.orders_view.load_orders()

    def add_product(self):
        self.product_edit_window = ProductEditWindow()
        self.product_edit_window.product_saved.connect(self.on_product_saved)
        self.product_edit_window.show()

    def edit_product(self, article):
        self.product_edit_window = ProductEditWindow(article)
        self.product_edit_window.product_saved.connect(self.on_product_saved)
        self.product_edit_window.show()

    def on_product_saved(self):
        if self.products_view:
            self.products_view.load_products()

    def add_order(self):
        self.order_edit_window = OrderEditWindow()
        self.order_edit_window.order_saved.connect(self.on_order_saved)
        self.order_edit_window.show()

    def edit_order(self, order_id):
        self.order_edit_window = OrderEditWindow(order_id)
        self.order_edit_window.order_saved.connect(self.on_order_saved)
        self.order_edit_window.show()

    def on_order_saved(self):
        if self.orders_view:
            self.orders_view.load_orders()

    def logout(self):
        reply = QMessageBox.question(
            self, 'Подтверждение',
            'Вы уверены, что хотите выйти?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.close()
            self.current_user = None
            self.products_view = None
            self.orders_view = None
            self.show_login()


def main():
    ensure_dirs()

    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    font = app.font()
    font.setFamily('Times New Roman')
    font.setPointSize(10)
    app.setFont(font)

    window = MainWindow()

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()