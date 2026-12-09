import mysql.connector

from app.config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_DATABASE


class Database:
    def __init__(self):
        self.connection = None

    def conectar(self):
        self.connection = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_DATABASE
        )
        print('Conexão com o banco estabelecida com sucesso!')
        return self.connection

    def obter_dados(self, query, valores=None):
        if not self.connection or not self.connection.is_connected():
            self.conectar()

        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(query, valores)
            dados = cursor.fetchall()
            self.connection.commit()
            return dados
        except Exception:
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    def executar_query(self, query, valores=None):
        if not self.connection or not self.connection.is_connected():
            self.conectar()

        cursor = self.connection.cursor()
        try:
            cursor.execute(query, valores)
            self.connection.commit()
            return cursor.lastrowid or cursor.rowcount
        except Exception:
            self.connection.rollback()
            raise
        finally:
            cursor.close()


db = Database()