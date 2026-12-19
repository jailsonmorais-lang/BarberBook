import argparse
from datetime import datetime, timedelta, timezone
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


# Confere se as credenciais existem e estão fora da pasta do projeto.
def validar_arquivo_opcoes(arquivo_opcoes):
    caminho = Path(arquivo_opcoes).resolve()
    raiz_projeto = Path(__file__).resolve().parent.parent
    if caminho == raiz_projeto or raiz_projeto in caminho.parents:
        raise ValueError('O arquivo de credenciais precisa ficar fora do repositório.')
    if not caminho.is_file():
        raise ValueError('O arquivo de credenciais MySQL não existe.')
    if os.name != 'nt' and caminho.stat().st_mode & 0o077:
        raise ValueError('Restrinja as permissões do arquivo de credenciais a chmod 600.')
    return caminho


# Monta o comando que o MySQL usa para exportar o banco.
def criar_comando_dump(executavel, arquivo_opcoes, banco):
    return [
        executavel,
        f'--defaults-extra-file={arquivo_opcoes}',
        '--single-transaction',
        '--routines',
        '--triggers',
        '--events',
        banco
    ]


# Cria uma cópia compactada do banco e remove cópias antigas.
def executar_backup(diretorio, arquivo_opcoes, retencao_dias, agora=None):
    if not arquivo_opcoes:
        raise ValueError('Defina MYSQL_CNF_FILE para o arquivo de credenciais MySQL.')
    opcoes_mysql = validar_arquivo_opcoes(arquivo_opcoes)
    if not diretorio:
        raise ValueError('Defina BACKUP_DIR para um destino seguro fora do repositório.')
    if retencao_dias < 1:
        raise ValueError('A retenção precisa ser de pelo menos um dia.')

    executavel = shutil.which(os.getenv('MYSQLDUMP_BIN', 'mysqldump'))
    if not executavel:
        raise RuntimeError('mysqldump não foi encontrado no PATH.')

    # O destino precisa ficar fora do projeto, para não ser enviado ao Git.
    pasta = Path(diretorio).resolve()
    raiz_projeto = Path(__file__).resolve().parent.parent
    if pasta == raiz_projeto or raiz_projeto in pasta.parents:
        raise ValueError('O destino dos backups precisa ficar fora do repositório.')
    pasta.mkdir(parents=True, exist_ok=True)
    instante = agora or datetime.now(timezone.utc)
    nome = f"barberbook_{instante.strftime('%Y%m%dT%H%M%SZ')}.sql.gz"
    destino = pasta / nome
    descritor, temporario = tempfile.mkstemp(
        prefix='barberbook_', suffix='.partial', dir=str(pasta)
    )
    os.close(descritor)

    # Primeiro grava em um arquivo temporário; só depois de sucesso usa o nome final.
    try:
        with gzip.open(temporario, 'wb') as saida:
            # stdout recebe a cópia; stderr captura mensagens de erro do MySQL.
            resultado = subprocess.run(
                criar_comando_dump(executavel, str(opcoes_mysql), DB_DATABASE),
                stdout=saida,
                stderr=subprocess.PIPE,
                check=False
            )
        if resultado.returncode:
            detalhe = resultado.stderr.decode('utf-8', errors='replace').strip()
            raise RuntimeError(f'mysqldump falhou: {detalhe or "erro sem detalhes"}')

        if os.path.getsize(temporario) == 0:
            raise RuntimeError('mysqldump não gerou conteúdo; o backup foi descartado.')
        os.replace(temporario, destino)
    except Exception:
        if os.path.exists(temporario):
            os.remove(temporario)
        raise

    # Apaga apenas cópias com o padrão do BarberBook que passaram da retenção.
    limite = instante - timedelta(days=retencao_dias)
    for backup_antigo in pasta.glob('barberbook_*.sql.gz'):
        if backup_antigo != destino and datetime.fromtimestamp(
                backup_antigo.stat().st_mtime, timezone.utc) < limite:
            backup_antigo.unlink()
    return destino


# Lê as opções digitadas no terminal e inicia a criação da cópia.
def principal():
    analisador = argparse.ArgumentParser(description='Cria backup gzip do banco MySQL do BarberBook.')
    analisador.add_argument('--diretorio', default=os.getenv('BACKUP_DIR'))
    analisador.add_argument(
        '--opcoes-mysql',
        default=os.getenv('MYSQL_CNF_FILE'),
        help='Arquivo [client] com credenciais; também pode ser definido em MYSQL_CNF_FILE.'
    )
    analisador.add_argument(
        '--retencao-dias',
        type=int,
        default=int(os.getenv('BACKUP_RETENTION_DAYS', '30'))
    )
    argumentos = analisador.parse_args()
    destino = executar_backup(
        argumentos.diretorio, argumentos.opcoes_mysql, argumentos.retencao_dias
    )
    print(f'Backup criado: {destino}')


if __name__ == '__main__':
    try:
        principal()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as erro:
        print(f'Falha ao criar backup: {erro}', file=sys.stderr)
        raise SystemExit(1)
