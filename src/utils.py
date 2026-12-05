import os
from datetime import datetime
from PyQt5.QtWidgets import QMessageBox

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_DIR = os.path.join(BASE_DIR, 'images')
PRODUCT_IMAGES_DIR = os.path.join(IMAGE_DIR, 'product_images')
LOGO_PATH = os.path.join(IMAGE_DIR, 'logo.png')
PLACEHOLDER_PATH = os.path.join(IMAGE_DIR, 'placeholder.png')
ICON_PATH = os.path.join(IMAGE_DIR, 'app_icon.ico')

COLORS = {
    'primary': '#7FFF00',
    'accent': '#00FA9A',
    'high_discount': '#2E8B57',
    'out_of_stock': '#87CEEB',
    'discounted': 'black',
    'normal': 'black',
    'success': '#7FFF00',
    'warning': '#FFA500',
    'error': '#FF6B6B'
}


def show_message(parent, title, text, icon=QMessageBox.Information):
    msg = QMessageBox(parent)
    msg.setWindowTitle(title)
    msg.setText(text)

    if icon == QMessageBox.Critical:
        msg.setIcon(QMessageBox.Critical)
    elif icon == QMessageBox.Warning:
        msg.setIcon(QMessageBox.Warning)
    else:
        msg.setIcon(QMessageBox.Information)

    msg.exec_()

def validate_price(price_str):
    try:
        price = float(price_str)
        if price < 0:
            return False, "Цена не может быть отрицательной"
        return True, price
    except ValueError:
        return False, "Некорректный формат цены"

def validate_discount(discount_str):
    try:
        discount = int(discount_str)
        if discount < 0 or discount > 100:
            return False, "Скидка должна быть от 0 до 100%"
        return True, discount
    except ValueError:
        return False, "Некорректный формат скидки"

def format_price(price, discount=0):
    if discount > 0:
        final_price = price * (100 - discount) / 100
        return f'<span style="text-decoration: line-through; color: red;">{price:,.2f} руб.</span> <span style="color: black;">{final_price:,.2f} руб.</span>'
    return f'{price:,.2f} руб.'

def ensure_dirs():
    os.makedirs(PRODUCT_IMAGES_DIR, exist_ok=True)
    os.makedirs(os.path.join(BASE_DIR, 'forms'), exist_ok=True)