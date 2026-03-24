import sys
import psycopg2
import pandas as pd

DATABASE_CONFIG = {
    'dbname': 'magazinzinzin',
    'user': 'postgres',
    'password': '123456789',
    'host': 'localhost',
    'port': '5433'
}

EXCEL_FILES_PATH = r"C:\Users\Victorea\OneDrive\Desktop"


def get_database_connection():
    try:
        return psycopg2.connect(**DATABASE_CONFIG)
    except Exception as error:
        print(f"Ошибка подключения к БД: {error}")
        return None


def import_pickup_points(database_cursor):
    file_path = f"{EXCEL_FILES_PATH}\\Пункты выдачи_import.xlsx"
    dataframe = pd.read_excel(file_path, header=None)

    for row_value in dataframe[0]:
        if pd.notna(row_value):
            address_string = str(row_value).strip()
            postcode_value = address_string[:6]
            address_value = address_string[6:].strip(" ,")
            database_cursor.execute(
                """INSERT INTO pickup_points (postcode, address) 
                VALUES (%s, %s) ON CONFLICT DO NOTHING""",
                (postcode_value, address_value)
            )


def import_products(database_cursor):
    file_path = f"{EXCEL_FILES_PATH}\\Tovar.xlsx"
    dataframe = pd.read_excel(file_path).rename(columns={
        'Артикул': 'article',
        'Наименование товара': 'name',
        'Единица измерения': 'unit',
        'Цена': 'price',
        'Поставщик': 'supplier',
        'Производитель': 'manufacturer',
        'Категория товара': 'category',
        'Действующая скидка': 'discount',
        'Кол-во на складе': 'stock',
        'Описание товара': 'description',
        'Фото': 'photo'
    })

    for _, row_data in dataframe.iterrows():
        database_cursor.execute(
            """INSERT INTO products (
                article, name, unit, price, supplier, manufacturer,
                category, discount, stock, description, photo
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) 
            ON CONFLICT DO NOTHING""",
            (
                row_data['article'],
                row_data['name'],
                row_data['unit'],
                row_data['price'],
                row_data['supplier'],
                row_data['manufacturer'],
                row_data['category'],
                row_data['discount'],
                row_data['stock'],
                row_data['description'],
                row_data['photo']
            )
        )


def import_users(database_cursor):
    file_path = f"{EXCEL_FILES_PATH}\\user_import.xlsx"
    dataframe = pd.read_excel(file_path).rename(columns={
        'Логин': 'login',
        'ФИО': 'full_name',
        'Роль сотрудника': 'role',
        'Пароль': 'password'
    })

    for _, row_data in dataframe.iterrows():
        database_cursor.execute(
            """INSERT INTO users (login, full_name, role, password) 
            VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING""",
            (
                row_data['login'],
                row_data['full_name'],
                row_data['role'],
                row_data['password']
            )
        )


def import_orders(database_cursor):
    database_cursor.execute(
        "SELECT postcode FROM pickup_points ORDER BY postcode"
    )
    pickup_postcodes_list = [
        row_data[0] for row_data in database_cursor.fetchall()
    ]

    database_cursor.execute("SELECT full_name, login FROM users")
    full_name_to_login_dict = {
        row_data[0]: row_data[1]
        for row_data in database_cursor.fetchall()
    }

    file_path = f"{EXCEL_FILES_PATH}\\Заказ_import.xlsx"
    dataframe = pd.read_excel(file_path)

    for _, row_data in dataframe.iterrows():
        try:
            order_number_value = int(row_data['Номер заказа'])

            try:
                order_date_value = pd.to_datetime(
                    row_data['Дата заказа']
                ).date()
            except Exception:
                order_date_value = None

            try:
                delivery_date_value = pd.to_datetime(
                    row_data['Дата доставки']
                ).date()
            except Exception:
                delivery_date_value = None

            pickup_index_value = int(
                row_data['Адрес пункта выдачи']
            ) - 1
            pickup_postcode_value = pickup_postcodes_list[
                pickup_index_value
            ] if 0 <= pickup_index_value < len(
                pickup_postcodes_list
            ) else pickup_postcodes_list[0]

            customer_full_name_value = str(
                row_data['ФИО авторизированного клиента']
            ).strip()
            customer_login_value = full_name_to_login_dict.get(
                customer_full_name_value
            )
            if customer_login_value is None:
                continue

            try:
                pickup_code_value = int(
                    row_data['Код для получения']
                )
            except Exception:
                pickup_code_value = None

            order_status_value = str(
                row_data['Статус заказа']
            ).strip() if pd.notna(
                row_data['Статус заказа']
            ) else 'Новый'

            database_cursor.execute(
                """INSERT INTO orders (
                    order_number, order_date, delivery_date,
                    pickup_postcode, customer_login, code, status
                ) VALUES (%s, %s, %s, %s, %s, %s, %s) 
                ON CONFLICT DO NOTHING""",
                (
                    order_number_value,
                    order_date_value,
                    delivery_date_value,
                    pickup_postcode_value,
                    customer_login_value,
                    pickup_code_value,
                    order_status_value
                )
            )

            order_items_string = str(
                row_data['Артикул заказа']
            ) if pd.notna(
                row_data['Артикул заказа']
            ) else ""
            items_parts_list = [
                part.strip() for part in order_items_string.split(',')
                if part.strip()
            ]
            for item_index in range(0, len(items_parts_list) - 1, 2):
                article_value = items_parts_list[item_index]
                try:
                    quantity_value = int(
                        items_parts_list[item_index + 1]
                    )
                except Exception:
                    quantity_value = 1
                database_cursor.execute(
                    """INSERT INTO order_items (
                        order_number, article, quantity
                    ) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING""",
                    (
                        order_number_value,
                        article_value,
                        quantity_value
                    )
                )
        except Exception as order_error:
            print(f"  [!!] Ошибка заказа: {order_error}")
            continue


def main():
    """Главная функция импорта данных."""
    print("Запуск импорта данных...")

    database_connection = get_database_connection()
    if database_connection is None:
        return

    database_cursor = database_connection.cursor()

    try:
        import_pickup_points(database_cursor)
        database_connection.commit()
        print("[OK] Пункты выдачи загружены")
    except Exception as error:
        print(f"[!!] Ошибка импорта пунктов выдачи: {error}")

    try:
        import_products(database_cursor)
        database_connection.commit()
        print("[OK] Товары загружены")
    except Exception as error:
        print(f"[!!] Ошибка импорта товаров: {error}")

    try:
        import_users(database_cursor)
        database_connection.commit()
        print("[OK] Пользователи загружены")
    except Exception as error:
        print(f"[!!] Ошибка импорта пользователей: {error}")

    try:
        import_orders(database_cursor)
        database_connection.commit()
        print("[OK] Заказы загружены")
    except Exception as error:
        print(f"Ошибка импорта заказов: {error}")

    database_cursor.close()
    database_connection.close()
    print("Импорт завершён")


if __name__ == "__main__":
    main()