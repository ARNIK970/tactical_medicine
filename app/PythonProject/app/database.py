import psycopg2

# Параметры подключения
DB_CONFIG = {
    "dbname": "tactical_medicine",
    "user": "TEMNIK",
    "password": "ARNIKI334",
    "host": "localhost",
    "port": "5555",
}

# Функция для подключения к базе данных
def get_database_connection():
    conn = psycopg2.connect(**DB_CONFIG)
    return conn
