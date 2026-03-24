import os
import sys
import psycopg2
from PyQt5 import QtWidgets, QtGui, uic, QtCore

# настройки
DB_CONFIG = {
    "dbname": "magazinzinzin",
    "user": "postgres",
    "password": "123456789",
    "host": "localhost",
    "port": "5433",
}

# пути
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_PATH = os.path.join(BASE_DIR, "UI")
PHOTO_PATH = os.path.join(BASE_DIR, "photo")
RESOURCES_PATH = os.path.join(BASE_DIR, "resources")

PLACEHOLDER_PATH = os.path.join(RESOURCES_PATH, r"C:\Users\Victorea\IdeaProjects\demo\demoex\photo\picture.png")
APP_ICON_PATH = os.path.join(RESOURCES_PATH, r"C:\Users\Victorea\IdeaProjects\demo\demoex\photo\Icon.ico")
LOGO_PATH = os.path.join(RESOURCES_PATH, r"C:\Users\Victorea\IdeaProjects\demo\demoex\photo\Icon.JPG")

DISCOUNT_HIGHLIGHT_COLOR = "#2E8B57"
OUT_OF_STOCK_COLOR = "#87CEFA"
DEFAULT_CARD_COLOR = "#FFFFFF"

# бд
def get_db_connection():
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print("Ошибка подключения к базе:", e)
        return None

# окно авторизации
class LoginWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(UI_PATH, "LoginWindow.ui"), self)
        self.setWindowTitle("Авторизация")

        # Подключаем кнопки
        self.btnLogin.clicked.connect(self.try_login)
        self.btnGuest.clicked.connect(self.continue_as_guest)
        self.loginEdit.returnPressed.connect(self.try_login)
        self.passwordEdit.returnPressed.connect(self.try_login)

        # Добавим лейбл для сообщений
        self.msg_label = QtWidgets.QLabel("")
        self.verticalLayout.addWidget(self.msg_label)
        self.msg_label.setAlignment(QtCore.Qt.AlignCenter)
        self.msg_label.setStyleSheet("color: red;")

        # Установим логотип
        if os.path.exists(LOGO_PATH):
            pixmap = QtGui.QPixmap(LOGO_PATH).scaled(180, 80, QtCore.Qt.KeepAspectRatio)
            if hasattr(self, "labelLogo"):
                self.labelLogo.setPixmap(pixmap)

    def try_login(self):
        login = self.loginEdit.text().strip()
        password = self.passwordEdit.text().strip()
        if not login or not password:
            self.msg_label.setText("Введите логин и пароль")
            return

        conn = get_db_connection()
        if not conn:
            self.msg_label.setText("Ошибка подключения к базе")
            return

        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT full_name, role FROM users WHERE login=%s AND password=%s",
                (login, password)
            )
            row = cur.fetchone()
            cur.close()
            conn.close()
        except:
            self.msg_label.setText("Ошибка чтения данных")
            return

        if row:
            self.open_main_window(row[0], row[1])
        else:
            self.msg_label.setText("Неверный логин или пароль")

    def continue_as_guest(self):
        self.open_main_window("Гость", "guest")

    def open_main_window(self, full_name, role):
        self.main_window = MainWindow(full_name, role)
        self.main_window.show()
        self.close()

# карточка товара
class ProductCard(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        uic.loadUi(os.path.join(UI_PATH, "mainwindow.ui"), self)

    def fill(self, row):
        article, name, price, manufacturer, photo, category, discount, stock, description, supplier, unit = row
        discount = discount or 0
        stock = stock or 0
        price = float(price or 0)
        final_price = price * (1 - discount/100)

        self.lblTitle.setText(f"{category or 'Без категории'} | {name}")
        self.lblDescription.setText(description or "-")
        self.lblManufacturer.setText(manufacturer or "-")
        self.provider.setText(supplier or "-")
        self.unit.setText(unit or "шт.")
        self.stock.setText(str(stock))
        self.label_2.setText(f"{discount}%")

        # цена со скидкой
        if discount > 0:
            self.price.setText(f"<span style='color:red;text-decoration:line-through'>{price:.2f} ₽</span> "
                               f"<span style='color:black'>{final_price:.2f} ₽</span>")
        else:
            self.price.setText(f"{price:.2f} ₽")

        # Фото товара
        image_path = os.path.join(PHOTO_PATH, photo) if photo else PLACEHOLDER_PATH
        if not os.path.exists(image_path):
            image_path = PLACEHOLDER_PATH
        pixmap = QtGui.QPixmap(image_path).scaled(120, 120, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        self.lblPhoto.setPixmap(pixmap)

        # Подсветка
        bg = DEFAULT_CARD_COLOR
        if stock <= 0:
            bg = OUT_OF_STOCK_COLOR
        elif discount > 15:
            bg = DISCOUNT_HIGHLIGHT_COLOR
        self.setStyleSheet(f"background-color: {bg}; border:1px solid #D9D9D9; border-radius:8px;")

# -------------------------- Главное окно --------------------------
class MainWindow(QtWidgets.QMainWindow):
    def __init__(self, full_name, role):
        super().__init__()
        self.full_name = full_name
        self.role = role
        self.setWindowTitle("Магазин обуви")
        self.setMinimumSize(900, 600)

        self.central_widget = QtWidgets.QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QtWidgets.QVBoxLayout(self.central_widget)

        # Верхняя панель
        self.top_layout = QtWidgets.QHBoxLayout()
        self.label_logo = QtWidgets.QLabel()
        self.label_logo.setFixedSize(140, 60)
        if os.path.exists(LOGO_PATH):
            pixmap = QtGui.QPixmap(LOGO_PATH).scaled(140,60, QtCore.Qt.KeepAspectRatio)
            self.label_logo.setPixmap(pixmap)
        self.label_title = QtWidgets.QLabel("Список товаров")
        self.label_title.setFont(QtGui.QFont("Arial", 14, QtGui.QFont.Bold))
        self.label_user = QtWidgets.QLabel(f"{self.full_name} ({self.role})")
        self.label_user.setFont(QtGui.QFont("Arial", 10, QtGui.QFont.Bold))
        self.btn_logout = QtWidgets.QPushButton("Выйти")
        self.btn_logout.clicked.connect(self.logout)
        self.top_layout.addWidget(self.label_logo)
        self.top_layout.addWidget(self.label_title)
        self.top_layout.addStretch()
        self.top_layout.addWidget(self.label_user)
        self.top_layout.addWidget(self.btn_logout)

        # Фильтры
        self.filter_layout = QtWidgets.QHBoxLayout()
        self.searchEdit = QtWidgets.QLineEdit()
        self.searchEdit.setPlaceholderText("Поиск по названию")
        self.categoryButton = QtWidgets.QComboBox()
        self.categoryButton.addItem("Все категории")
        self.suppliersButton = QtWidgets.QComboBox()
        self.suppliersButton.addItem("Все поставщики")
        self.filter_layout.addWidget(self.searchEdit)
        self.filter_layout.addWidget(self.categoryButton)
        self.filter_layout.addWidget(self.suppliersButton)
        self.filter_layout.addStretch()
        self.searchEdit.textChanged.connect(self.load_products)
        self.categoryButton.currentTextChanged.connect(self.load_products)
        self.suppliersButton.currentTextChanged.connect(self.load_products)

        # Список товаров
        self.scroll_area = QtWidgets.QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.content_widget = QtWidgets.QWidget()
        self.product_layout = QtWidgets.QVBoxLayout(self.content_widget)
        self.product_layout.setAlignment(QtCore.Qt.AlignTop)
        self.scroll_area.setWidget(self.content_widget)

        self.main_layout.addLayout(self.top_layout)
        self.main_layout.addLayout(self.filter_layout)
        self.main_layout.addWidget(self.scroll_area)

        self.fill_filters()
        self.load_products()

    def logout(self):
        self.login_window = LoginWindow()
        self.login_window.show()
        self.close()

    def fill_filters(self):
        conn = get_db_connection()
        if not conn: return
        try:
            cur = conn.cursor()
            cur.execute("SELECT DISTINCT category FROM products ORDER BY category")
            for row in cur.fetchall():
                self.categoryButton.addItem(row[0])
            cur.execute("SELECT DISTINCT supplier FROM products ORDER BY supplier")
            for row in cur.fetchall():
                self.suppliersButton.addItem(row[0])
            cur.close()
            conn.close()
        except:
            return

    def load_products(self):
        conn = get_db_connection()
        if not conn: return
        query = "SELECT article, name, price, manufacturer, photo, category, discount, stock, description, supplier, unit FROM products WHERE 1=1"
        params = []
        search_text = self.searchEdit.text().strip()
        if search_text:
            query += " AND name ILIKE %s"
            params.append(f"%{search_text}%")
        cat = self.categoryButton.currentText()
        if cat != "Все категории":
            query += " AND category=%s"
            params.append(cat)
        sup = self.suppliersButton.currentText()
        if sup != "Все поставщики":
            query += " AND supplier=%s"
            params.append(sup)
        query += " ORDER BY name"

        try:
            cur = conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()
            cur.close()
            conn.close()
        except:
            return

        # Очистка
        for i in reversed(range(self.product_layout.count())):
            w = self.product_layout.itemAt(i).widget()
            if w: w.deleteLater()

        for row in rows:
            card = ProductCard()
            card.fill(row)
            self.product_layout.addWidget(card)
        self.product_layout.addStretch()

# запуск 
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    if os.path.exists(APP_ICON_PATH):
        app.setWindowIcon(QtGui.QIcon(APP_ICON_PATH))
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())