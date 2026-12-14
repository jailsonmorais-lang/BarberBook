import mysql.connector

from app.config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_DATABASE


# Encapsula a conexão MySQL e as operações de consulta e gravação do aplicativo.
class Database:
    # Inicializa a camada de banco sem abrir a conexão antes de ela ser necessária.
    def __init__(self):
        self.connection = None

    # Abre uma conexão MySQL usando as configurações carregadas do ambiente.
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

    # Executa uma consulta de leitura e devolve as linhas como dicionários.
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
            # Desfaz a transação se a consulta falhar e deixa o erro ser tratado acima.
            self.connection.rollback()
            raise
        finally:
            cursor.close()

    # Executa uma instrução de escrita e devolve o ID inserido ou as linhas afetadas.
    def executar_query(self, query, valores=None):
        if not self.connection or not self.connection.is_connected():
            self.conectar()

        cursor = self.connection.cursor()
        try:
            cursor.execute(query, valores)
            self.connection.commit()
            return cursor.lastrowid or cursor.rowcount
        except Exception:
            # Desfaz a alteração incompleta e propaga o erro para o chamador.
            self.connection.rollback()
            raise
        finally:
            cursor.close()


# Compartilha uma instância de acesso ao banco entre os módulos do aplicativo.
db = Database()