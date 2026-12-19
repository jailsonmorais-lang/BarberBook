import getpass
import re
import sys
from pathlib import Path

# Permite encontrar a pasta app ao executar este arquivo pelo terminal.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bcrypt
import mysql.connector

from app.config import DB_DATABASE, DB_HOST, DB_PASSWORD, DB_PORT, DB_USER


# Verifica os mesmos requisitos de senha usados no cadastro de clientes.
def senha_valida(senha):
    return (
        len(senha) >= 8
        and len(senha.encode('utf-8')) <= 72
        and re.search(r'[A-Z]', senha)
        and re.search(r'[a-z]', senha)
        and re.search(r'\d', senha)
        and re.search(r'[^A-Za-z0-9]', senha)
        and not re.search(r'\s', senha)
    )


# Solicita os dados e cria uma conta de dono no banco configurado.
def principal():
    nome = input('Nome do responsável: ').strip()
    email = input('E-mail administrativo: ').strip().lower()
    if not re.fullmatch(r'.{3,150}', nome):
        raise ValueError('Informe um nome com 3 a 150 caracteres.')
    if len(email) > 100 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email):
        raise ValueError('Informe um endereço de e-mail válido.')

    # A senha é digitada sem aparecer na tela.
    senha = getpass.getpass('Senha (mínimo 8 caracteres, com maiúscula, minúscula, número e símbolo): ')
    confirmacao = getpass.getpass('Confirme a senha: ')
    if senha != confirmacao or not senha_valida(senha):
        raise ValueError('As senhas não conferem ou não atendem aos requisitos.')

    # Conecta ao banco informado nas configurações do projeto.
    conexao = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_DATABASE
    )
    cursor = conexao.cursor()
    try:
        cursor.execute('SELECT id FROM usuarios WHERE email = %s LIMIT 1', (email,))
        if cursor.fetchone():
            raise ValueError('Esse e-mail já existe. Não alterei a conta existente.')

        # Guarda somente o hash da senha, nunca a senha digitada.
        senha_hash = bcrypt.hashpw(senha.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        cursor.execute(
            '''
            INSERT INTO usuarios (nome, email, senha, whatsapp, tipo)
            VALUES (%s, %s, %s, NULL, 'dono')
            ''',
            (nome, email, senha_hash)
        )
        conexao.commit()
        print('Conta administrativa criada.')
    finally:
        cursor.close()
        conexao.close()


if __name__ == '__main__':
    try:
        principal()
    except (ValueError, mysql.connector.Error) as erro:
        print(f'Não foi possível criar a conta: {erro}', file=sys.stderr)
        raise SystemExit(1)
