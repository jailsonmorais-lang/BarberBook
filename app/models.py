import mysql.connector
from app.config import DB_HOST, DB_USER, DB_PASSWORD, DB_DATABASE, DB_PORT


class Database:
    def __init__(self):
        self.connection = None

    def conectar(self):
        self.connection = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_DATABASE,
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
    

