import os
from urllib.parse import quote_plus

from dotenv import load_dotenv


load_dotenv()

DB_ENGINE = os.getenv('DB_ENGINE', 'mysql+pymysql')
DB_HOST = os.getenv('MYSQLHOST') or os.getenv('DB_HOST', 'localhost')
DB_PORT = int(os.getenv('MYSQLPORT') or os.getenv('DB_PORT', '3306'))
DB_USER = os.getenv('MYSQLUSER') or os.getenv('DB_USER', 'root')
DB_PASSWORD = os.getenv('MYSQLPASSWORD') or os.getenv('DB_PASSWORD')
DB_DATABASE = (
    os.getenv('MYSQLDATABASE')
    or os.getenv('MYSQL_DATABASE')
    or os.getenv('DB_DATABASE')
    or os.getenv('DB_NAME', 'barbearia_db')
)

senha_sqlalchemy = quote_plus(DB_PASSWORD or '')


class Config:
    SQLALCHEMY_DATABASE_URI = (
        f'{DB_ENGINE}://{DB_USER}:{senha_sqlalchemy}@'
        f'{DB_HOST}:{DB_PORT}/{DB_DATABASE}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv('SECRET_KEY')