import mysql.connector
from app.config import MYSQLHOST, MYSQLUSER, MYSQLPASSWORD, MYSQLDATABASE, DB_PORT


class Database:
    def __init__(self):
        self.connection = None

    def conectar(self):
        self.connection = mysql.connector.connect(
            host=MYSQLHOST,
            user=MYSQLUSER,
            password=MYSQLPASSWORD,
            database=MYSQLDATABASE,
            port=DB_PORT
        )
        print('Conexão com o banco estabelecida com sucesso!')
        return self.connection
        
    def obter_dados(self, query, valores=None):
        if not self.connection or not self.connection.is_connected():
            self.conectar()
        escreva = self.connection.cursor(dictionary=True)
        try:
            escreva.execute(query, valores)
            return escreva.fetchall()
        finally:
            escreva.close()
    
    def executar_query(self, query, valores=None):
        if not self.connection or not self.connection.is_connected():
            self.conectar()
        escreva = self.connection.cursor()
        try:
            escreva.execute(query, valores)
            self.connection.commit()
            return escreva.lastrowid or escreva.rowcount
        except Exception:
            self.connection.rollback()
            raise
        finally:
            escreva.close()

db = Database()
    

