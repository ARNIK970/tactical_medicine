import psycopg2
from app import app

# Функция для подключения к базе данных
def get_database_connection():
    return psycopg2.connect(host=app.config['DB_SERVER'],
        port=app.config['DB_PORT'],
        user=app.config['DB_USER'],
        password=app.config['DB_PASSWORD'],
        dbname=app.config['DB_NAME'])

