from PyQt5.QtWidgets import QWidget, QMessageBox
from PyQt5.QtCore import pyqtSignal
from forms.login import Ui_LoginWindow
from src.models import DatabaseManager
from src.utils import show_message


class LoginWindow(QWidget, Ui_LoginWindow):
    login_success = pyqtSignal(object)
    guest_login = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setWindowTitle("Авторизация - ООО «Обувь»")

        self.pushButton_login.clicked.connect(self.login)
        self.pushButton_guest.clicked.connect(self.login_as_guest)
        self.lineEdit_password.returnPressed.connect(self.login)

        self.lineEdit_login.setText("94d5ous@gmail.com")
        self.lineEdit_password.setText("uzWC67")

    def login(self):
        login = self.lineEdit_login.text().strip()
        password = self.lineEdit_password.text().strip()

        if not login or not password:
            show_message(self, "Ошибка", "введите логин и пароль, затем повторите вход", QMessageBox.Critical)
            return

        user = DatabaseManager.authenticate(login, password)
        if user:
            self.login_success.emit(user)
        else:
            show_message(self, "Ошибка", "Неверный логин или пароль", QMessageBox.Critical)

    def login_as_guest(self):
        self.guest_login.emit()