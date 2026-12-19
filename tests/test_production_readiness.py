import gzip
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from app.models import db
from scripts.backup_mysql import executar_backup


# Agrupa os testes de configuração, agendamento, privacidade e cópia do banco.
class TestesDePreparacaoProducao(unittest.TestCase):
    # Prepara um aplicativo de teste sem conectar ao banco real.
    @classmethod
    def setUpClass(cls):
        cls.ambiente = patch.dict(os.environ, {
            'SECRET_KEY': 'test-only-secret-key',
            'SESSION_COOKIE_SECURE': 'true',
            'RATELIMIT_STORAGE_URI': 'memory://',
            'GOOGLE_CLIENT_ID': 'test-client-id',
            'GOOGLE_CLIENT_SECRET': 'test-client-secret',
            'PRIVACY_CONTROLLER_NAME': 'Barbearia de Teste',
            'PRIVACY_CONTACT_EMAIL': 'privacidade@example.com',
            'PRIVACY_EFFECTIVE_DATE': '2026-12-17'
        })
        cls.ambiente.start()
        with patch.object(db, 'conectar', return_value=None):
            cls.app = create_app()
        cls.app.config['TESTING'] = True

    # Restaura as variáveis de ambiente depois dos testes.
    @classmethod
    def tearDownClass(cls):
        cls.ambiente.stop()

    # Confirma que o cookie recebe as proteções configuradas para produção.
    def test_cookie_de_sessao_seguro_quando_ativado(self):
        cliente = self.app.test_client()
        resposta = cliente.get('/login-adm')
        cookie = resposta.headers.get('Set-Cookie', '')

        self.assertIn('Secure', cookie)
        self.assertIn('HttpOnly', cookie)
        self.assertIn('SameSite=Lax', cookie)

    # Uma operação que altera dados deve exigir o token de segurança.
    def test_requisicao_de_alteracao_exige_token_csrf(self):
        cliente = self.app.test_client()
        resposta = cliente.post('/login-painel', json={
            'email': 'nao-existe@example.com',
            'senha': 'Senha-Forte-123!'
        })

        self.assertEqual(resposta.status_code, 400)
        self.assertIn('Token de segurança inválido', resposta.get_json()['erro'])

    # Cinco erros de login devem levar ao bloqueio temporário da próxima tentativa.
    def test_login_administrativo_limita_tentativas_invalidas(self):
        cliente = self.app.test_client()
        cliente.environ_base['REMOTE_ADDR'] = '198.51.100.77'
        cliente.get('/login-adm')
        with cliente.session_transaction() as sessao_navegador:
            token_csrf = sessao_navegador['_csrf_token']

        with patch.object(db, 'obter_dados', return_value=[]):
            for _ in range(5):
                resposta = cliente.post(
                    '/login-painel',
                    json={
                        'email': 'nao-existe@example.com',
                        'senha': 'Senha-Forte-123!'
                    },
                    headers={'X-CSRF-Token': token_csrf}
                )
                self.assertEqual(resposta.status_code, 401)

            resposta = cliente.post(
                '/login-painel',
                json={
                    'email': 'nao-existe@example.com',
                    'senha': 'Senha-Forte-123!'
                },
                headers={'X-CSRF-Token': token_csrf}
            )

        self.assertEqual(resposta.status_code, 429)
        self.assertIn('Muitas tentativas', resposta.get_json()['erro'])

    # Um horário já ocupado não deve gerar uma nova gravação.
    def test_agendamento_verifica_conflitos_antes_de_gravar(self):
        cliente = self.app.test_client()
        cliente.get('/login-adm')
        with cliente.session_transaction() as sessao_navegador:
            token_csrf = sessao_navegador['_csrf_token']
            sessao_navegador['usuario_id'] = 7
            sessao_navegador['usuario_nome'] = 'Cliente de Teste'
            sessao_navegador['whatsapp'] = '61999999999'

        dados_agendamento = {
            'nome_cliente': 'Cliente de Teste',
            'whatsapp': '61999999999',
            'corte_nome': 'Corte Clássico',
            'corte_descricao': 'descrição enviada pelo navegador',
            'tempo_corte': '00:45:00',
            'corte_preco': '1.00',
            'data_hora': '2030-01-02 10:00:00',
            'barbeiro': 'João',
            'observacao': ''
        }
        cabecalhos = {'X-CSRF-Token': token_csrf}

        with patch.object(db, 'obter_dados', return_value=[{'id': 88}]), \
                patch.object(db, 'executar_query') as gravar:
            resposta = cliente.post(
                '/agendamentos', json=dados_agendamento, headers=cabecalhos
            )

        self.assertEqual(resposta.status_code, 409)
        gravar.assert_not_called()

    # O servidor deve usar seus próprios valores de preço e duração.
    def test_agendamento_usa_preco_do_servidor_quando_horario_esta_livre(self):
        cliente = self.app.test_client()
        cliente.get('/login-adm')
        with cliente.session_transaction() as sessao_navegador:
            token_csrf = sessao_navegador['_csrf_token']
            sessao_navegador['usuario_id'] = 7
            sessao_navegador['usuario_nome'] = 'Cliente de Teste'
            sessao_navegador['whatsapp'] = '61999999999'

        dados_agendamento = {
            'nome_cliente': 'Cliente de Teste',
            'whatsapp': '61999999999',
            'corte_nome': 'Corte Clássico',
            'corte_descricao': 'valor adulterado pelo navegador',
            'tempo_corte': '00:01:00',
            'corte_preco': '0.01',
            'data_hora': '2030-01-02 10:00:00',
            'barbeiro': 'João',
            'observacao': ''
        }
        with patch.object(db, 'obter_dados', return_value=[]), \
                patch.object(db, 'executar_query', return_value=123) as gravar, \
                patch('app.clientes_routes.enviar_notificacao_novo_agendamento'):
            resposta = cliente.post(
                '/agendamentos',
                json=dados_agendamento,
                headers={'X-CSRF-Token': token_csrf}
            )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.get_json()['id'], 123)
        parametros = gravar.call_args.args[1]
        self.assertEqual(parametros[5], '00:45:00')
        self.assertEqual(parametros[6], 35)

    # Verifica se o aviso público mostra os dados de contato configurados.
    def test_aviso_de_privacidade_e_publico_e_mostra_contato(self):
        resposta = self.app.test_client().get('/privacidade')

        self.assertEqual(resposta.status_code, 200)
        self.assertIn('Barbearia de Teste', resposta.get_data(as_text=True))
        self.assertIn('privacidade@example.com', resposta.get_data(as_text=True))

    # A senha não deve ser passada como argumento no comando de cópia.
    def test_comando_de_copia_usa_arquivo_de_opcoes_sem_senha_no_argumento(self):
        from scripts.backup_mysql import criar_comando_dump

        comando = criar_comando_dump(
            'mysqldump.exe',
            r'C:\private\mysql-client.cnf',
            'barbearia_db'
        )

        self.assertEqual(comando[0], 'mysqldump.exe')
        self.assertEqual(comando[1], r'--defaults-extra-file=C:\private\mysql-client.cnf')
        self.assertIn('barbearia_db', comando)
        self.assertFalse(any('password' in argumento.lower() for argumento in comando))

    # Simula a exportação para testar a cópia sem acessar um banco real.
    def test_copia_compactada_sem_acessar_banco_real(self):
        with tempfile.TemporaryDirectory() as pasta_temporaria:
            raiz = Path(pasta_temporaria)
            arquivo_opcoes = raiz / 'mysql-client.cnf'
            arquivo_opcoes.write_text('[client]\nuser=test\npassword=test\n', encoding='utf-8')
            if os.name != 'nt':
                arquivo_opcoes.chmod(0o600)

            # Estes nomes são exigidos pelos argumentos recebidos de subprocess.run.
            def gravar_dump_simulado(_comando, stdout, stderr, check):
                stdout.write(b'-- backup de teste')
                return subprocess.CompletedProcess(_comando, 0, b'', b'')

            with patch('scripts.backup_mysql.shutil.which', return_value='mysqldump'), \
                    patch('scripts.backup_mysql.subprocess.run', side_effect=gravar_dump_simulado):
                backup = executar_backup(
                    raiz / 'destino',
                    arquivo_opcoes,
                    30
                )

            with gzip.open(backup, 'rb') as conteudo:
                self.assertEqual(conteudo.read(), b'-- backup de teste')
            self.assertFalse(list((raiz / 'destino').glob('*.partial')))


if __name__ == '__main__':
    unittest.main()
