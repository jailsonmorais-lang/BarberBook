from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix
from flask import jsonify, request, session
import hmac
import os
import secrets
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import timedelta

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri='memory://')


# Cria e configura o aplicativo Flask, registra rotas e prepara os serviços globais.
def create_app():
    load_dotenv()
    # Libera as opções OAuth de desenvolvimento somente quando o modo debug está ativo.
    if os.getenv('FLASK_DEBUG') == '1':
        os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
        os.environ['OAUTHLIB_RELAX_TOKEN_SCOPE'] = '1'

    # Define as pastas de templates e arquivos estáticos usadas pelo Flask.
    app = Flask(__name__,
                instance_relative_config=True,
                template_folder='templates',
                static_folder='static'
                )
    limiter.init_app(app)

    # Informa ao Flask os dados de proxy do Railway para identificar HTTPS e IP do cliente.
    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=1,
        x_proto=1,
        x_host=1,
        x_prefix=1
    )
    app.config['PREFERRED_URL_SCHEME'] = 'https'

    # Exige uma chave estável para assinar cookies e proteger os dados da sessão.
    secret_key = os.getenv('SECRET_KEY')
    if not secret_key:
        raise RuntimeError('A variável SECRET_KEY precisa estar configurada.')
    app.secret_key = secret_key
    app.config.update(
        # Restringe acesso ao cookie e define as regras de envio entre sites.
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv(
            'SESSION_COOKIE_SECURE', 'false').strip().lower() == 'true',
        # Define o prazo máximo dos cookies marcados como sessões permanentes.
        PERMANENT_SESSION_LIFETIME=timedelta(days=30)
    )  # No painel da hospedagem = SESSION_COOKIE_SECURE=true

    # Entrega o manifesto PWA no caminho padrão reconhecido pelos navegadores.
    @app.get('/manifest.webmanifest')
    def web_app_manifest():
        resposta = app.send_static_file('manifest.webmanifest')
        resposta.headers['Content-Type'] = 'application/manifest+json'
        return resposta

    # Responde ao pedido padrão do navegador para o favicon do site.
    @app.get('/favicon.ico')
    def favicon():
        return app.send_static_file('assets/favicon.ico/tesoura.ico')

    # Gera o token CSRF da sessão e valida requisições que alteram dados.
    @app.before_request
    def protect_state_changing_requests():
        if '_csrf_token' not in session:
            session['_csrf_token'] = secrets.token_urlsafe(32)

        if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            token_recebido = (
                request.headers.get('X-CSRF-Token')
                or request.form.get('csrf_token')
            )
            token_sessao = session.get('_csrf_token', '')
            if not token_recebido or not hmac.compare_digest(token_recebido, token_sessao):
                return jsonify({'erro': 'Token de segurança inválido. Atualize a página e tente novamente.'}), 400

    # Disponibiliza o token CSRF para os templates HTML renderizados pelo Flask.
    @app.context_processor
    def fornecer_token_csrf():
        if '_csrf_token' not in session:
            session['_csrf_token'] = secrets.token_urlsafe(32)
        return {'csrf_token': session['_csrf_token']}

    # Registra as rotas de clientes, painel e autenticação Google na aplicação.
    from .clientes_routes import cliente_routes
    from .painel_routes import adm_routes

    app.register_blueprint(cliente_routes)
    app.register_blueprint(adm_routes)

    from app.clientes_routes import google_blueprint
    app.register_blueprint(google_blueprint, url_prefix='/login')

    from app.models import db

    # Abre a conexão principal com o banco antes de devolver o app ao servidor.
    db.conectar()

    return app
