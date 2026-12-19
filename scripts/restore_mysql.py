import argparse
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

# Permite encontrar a pasta app ao executar este arquivo pelo terminal.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import DB_DATABASE


# Importa a cópia para o banco configurado; as tabelas atuais podem ser substituídas.
def restaurar_backup(arquivo_backup, arquivo_opcoes, confirmado):
    origem = Path(arquivo_backup).resolve()
    if not origem.is_file() or origem.suffixes[-2:] != ['.sql', '.gz']:
        raise ValueError('Informe um arquivo de backup .sql.gz existente.')
    if not arquivo_opcoes or not Path(arquivo_opcoes).is_file():
        raise ValueError('Defina MYSQL_CNF_FILE para o arquivo de credenciais MySQL.')
    if not confirmado:
        raise ValueError('A restauração sobrescreve tabelas; use --confirmar-sobrescrita.')

    executavel = shutil.which(os.getenv('MYSQL_BIN', 'mysql'))
    if not executavel:
        raise RuntimeError('O cliente mysql não foi encontrado no PATH.')

    # Passa as credenciais pelo arquivo de opções, não pelo comando digitado.
    comando = [
        executavel,
        f'--defaults-extra-file={Path(arquivo_opcoes).resolve()}',
        DB_DATABASE
    ]
    # Descompacta a cópia e envia o conteúdo diretamente ao cliente MySQL.
    with tempfile.TemporaryFile() as erros:
        # stdin recebe os dados da cópia; stderr guarda erros do comando.
        processo = subprocess.Popen(comando, stdin=subprocess.PIPE, stderr=erros)
        try:
            with gzip.open(origem, 'rb') as entrada:
                shutil.copyfileobj(entrada, processo.stdin)
            processo.stdin.close()
            codigo_saida = processo.wait()
        except Exception:
            processo.kill()
            processo.wait()
            raise

        if codigo_saida:
            erros.seek(0)
            detalhe = erros.read(4000).decode('utf-8', errors='replace').strip()
            raise RuntimeError(f'A restauração falhou: {detalhe or "erro sem detalhes"}')


# Pede confirmação no terminal antes de iniciar a restauração.
def principal():
    analisador = argparse.ArgumentParser(
        description='Restaura um backup MySQL do BarberBook; as tabelas atuais serão substituídas.'
    )
    analisador.add_argument('arquivo_backup')
    analisador.add_argument(
        '--opcoes-mysql',
        default=os.getenv('MYSQL_CNF_FILE'),
        help='Arquivo [client] com credenciais; também pode ser definido em MYSQL_CNF_FILE.'
    )
    analisador.add_argument(
        '--confirmar-sobrescrita',
        action='store_true',
        help='Obrigatório para habilitar a restauração.'
    )
    argumentos = analisador.parse_args()
    if not argumentos.confirmar_sobrescrita:
        raise ValueError('Confirme a operação com --confirmar-sobrescrita.')
    confirmacao = input(
        f'Isso substituirá tabelas no banco {DB_DATABASE}. Digite RESTAURAR para continuar: '
    )
    if confirmacao != 'RESTAURAR':
        raise ValueError('Restauração cancelada.')
    restaurar_backup(
        argumentos.arquivo_backup, argumentos.opcoes_mysql, confirmado=True
    )
    print('Restauração concluída.')


if __name__ == '__main__':
    try:
        principal()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as erro:
        print(f'Falha ao restaurar backup: {erro}', file=sys.stderr)
        raise SystemExit(1)
