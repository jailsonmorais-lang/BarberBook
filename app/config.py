import os
from urllib.parse import quote_plus

from dotenv import load_dotenv


# Carrega as variáveis do arquivo .env durante o desenvolvimento local.
load_dotenv()

# Prioriza os nomes de variáveis usados pelo Railway e mantém alternativas locais.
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

# Codifica caracteres especiais da senha para que possam ser usados na URL do banco.
senha_sqlalchemy = quote_plus(DB_PASSWORD or '')


# Reúne as configurações usadas pelo SQLAlchemy para conectar ao banco de dados.
class Config:
    SQLALCHEMY_DATABASE_URI = (
        f'{DB_ENGINE}://{DB_USER}:{senha_sqlalchemy}@'
        f'{DB_HOST}:{DB_PORT}/{DB_DATABASE}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv('SECRET_KEY')