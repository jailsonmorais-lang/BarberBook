from flask import Blueprint, render_template, request, jsonify, session, redirect
from flask import current_app
from app.models import db
from app.agenda_service import (BARBEIROS, SERVICOS, config_dias, gerar_grade_horarios, horarios_livres)
import bcrypt
import secrets
import hmac
import hashlib
from datetime import datetime, timedelta
from app.email_service import enviar_email
import pytz
from flask_dance.contrib.google import make_google_blueprint, google
import os
import re
import logging
from app import limiter
from app.push_service import enviar_notificacao_novo_agendamento



# Agrupa os endereços e funções relacionados à área dos clientes.
cliente_routes = Blueprint('cliente', __name__)
logger = logging.getLogger(__name__)


# Lê o JSON da requisição e devolve um dicionário vazio se o conteúdo não for válido.
def json_dict():
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


# Retorna a data e hora atuais no fuso de Brasília.
def agora_brasilia():
    return datetime.now(pytz.timezone('America/Sao_Paulo')).replace(tzinfo=None)


# Verifica se a senha atende ao tamanho, variedade de caracteres e limites do bcrypt.
def senha_forte(senha):
    return (
        isinstance(senha, str)
        and len(senha) >= 8
        and len(senha.encode('utf-8')) <= 72
        and re.search(r'[A-Z]', senha)
        and re.search(r'[a-z]', senha)
        and re.search(r'\d', senha)
        and re.search(r'[^A-Za-z0-9]', senha)
        and not re.search(r'\s', senha)
    )


# Configura os dados e permissões solicitados ao Google durante o login OAuth.
google_blueprint = make_google_blueprint(
    client_id=os.getenv('GOOGLE_CLIENT_ID'),
    client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
    scope=['https://www.googleapis.com/auth/userinfo.email',
           'https://www.googleapis.com/auth/userinfo.profile',
           'openid'],
    redirect_to='cliente.google_login'
)


# Encerra a sessão do cliente e o redireciona para a página inicial.
@cliente_routes.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect('/')


# Autentica o cliente pelo Google, cria a conta se necessário e inicia a sessão.
@cliente_routes.route('/google/sucesso')
def google_login():
    try:
        # Confirma que o fluxo OAuth foi autorizado antes de consultar o perfil.
        if not google.authorized:
            return redirect('/')

        info = google.get('/oauth2/v2/userinfo')
        if not info.ok:
            logger.warning(
                'Google userinfo request failed with status %s', info.status_code)
            return jsonify({'erro': 'Não foi possível validar sua conta Google.'}), 502

        # Exige email verificado e nome antes de criar ou localizar a conta.
        dados = info.json()
        email_verificado = dados.get(
            'email_verified', dados.get('verified_email'))
        if (not isinstance(dados.get('email'), str)
                or not isinstance(dados.get('name'), str)
                or email_verificado is not True):
            return jsonify({'erro': 'A conta Google não retornou os dados necessários.'}), 400

        email = dados['email']
        nome = dados['name']
        if len(email) > 100 or not nome.strip() or len(nome) > 150:
            return jsonify({'erro': 'Os dados da conta Google não são válidos.'}), 400

        verifica_email = 'SELECT * FROM usuarios WHERE email = %s'
        usuario = db.obter_dados(verifica_email, (email,))

        # Cria a conta Google sem WhatsApp ou carrega a conta já existente.
        if not usuario:
            sql_guardar_dados = """
        INSERT INTO usuarios (nome, email, senha, whatsapp)
        VALUES (%s, %s, %s, %s)
        """
            valores = (
                nome,
                email,
                'GOOGLE_AUTH',
                None
            )

            resultado = db.executar_query(sql_guardar_dados, valores)
            session.clear()
            # Mantém o cliente conectado conforme o prazo permanente configurado no app.
            session.permanent = True
            session['usuario_id'] = resultado
            session['usuario_nome'] = nome
            session['whatsapp'] = None
            return redirect('/dashboard')
        else:
            session.clear()
            # Mantém o cliente conectado conforme o prazo permanente configurado no app.
            session.permanent = True
            session['usuario_id'] = usuario[0]['id']
            session['usuario_nome'] = usuario[0]['nome']
            session['whatsapp'] = usuario[0]['whatsapp']
            return redirect('/dashboard')

    except Exception as erro:
        logger.exception('Erro ao autenticar com Google')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Personaliza a mensagem exibida quando o limite de tentativas é atingido.
@cliente_routes.errorhandler(429)
def limite_tentativas_atingido(_erro):
    # Orienta de acordo com o formulário que atingiu o limite.
    if request.path == '/validar-codigo':
        mensagem = (
            'Muitas tentativas de validar o código. Aguarde um minuto. '
            'Se perdeu o código, solicite um novo.'
        )
        template = 'clientes/recuperacao-de-senha.html'
    else:
        mensagem = (
            'Muitas tentativas de login. Aguarde um minuto e tente novamente. '
            'Se esqueceu a senha, use o link "Esqueci a senha".'
        )
        template = 'clientes/login.html'

    if request.is_json:
        return jsonify({'erro': mensagem}), 429

    return render_template(template, erro_login=mensagem), 429


# Exibe o login e valida as credenciais para iniciar uma sessão de cliente.
@cliente_routes.route('/', methods=['GET', 'POST'])
@limiter.limit(
    '5 per minute',
    methods=['POST'],
    deduct_when=lambda resposta: resposta.status_code == 401
)
def pagina_inicial():
    if request.method == 'POST':
        # Devolve falhas no formato esperado pelo formulário ou pelo JavaScript.
        def responder_erro_login(mensagem, status):
            if request.is_json:
                return jsonify({'erro': mensagem}), status
            return render_template(
                'clientes/login.html',
                erro_login=mensagem), status
        try:
            if request.is_json:
                dados_login = request.get_json(silent=True)
                if not isinstance(dados_login, dict):
                    dados_login = {}
            else:
                dados_login = request.form.to_dict()
            dados_obrigatorios = ['email', 'senha']

            if not all(dados in dados_login for dados in dados_obrigatorios):
                return responder_erro_login('Faltam dados obrigatórios', 400)

            if not isinstance(dados_login['email'], str) or not isinstance(dados_login['senha'], str):
                return responder_erro_login('Email ou senha inválido.', 400)

            dados_login['email'] = dados_login['email'].strip().lower()

            verifica_email = 'SELECT * FROM usuarios WHERE email = %s'
            resultado = db.obter_dados(
                verifica_email, (dados_login['email'],))

            if not resultado:
                return responder_erro_login('Email ou senha inválido!', 401)

            # Compara a senha com o hash armazenado e bloqueia senha de conta Google.
            senha_bytes = dados_login['senha'].encode('utf-8')
            senha_hash_banco = resultado[0]['senha']

            if resultado[0]['senha'] == 'GOOGLE_AUTH':
                return responder_erro_login('Email ou senha inválido!', 401)

            senha_correta = bcrypt.checkpw(
                senha_bytes, senha_hash_banco.encode('utf-8'))

            if not senha_correta:
                return responder_erro_login('Email ou senha inválido!', 401)
            else:
                session.clear()
                # Mantém o cliente conectado conforme o prazo permanente configurado no app.
                session.permanent = True
                session['usuario_id'] = resultado[0]['id']
                session['usuario_nome'] = resultado[0]['nome']
                session['whatsapp'] = resultado[0]['whatsapp']
                if request.is_json:
                    return jsonify({'mensagem': 'Login realizado com sucesso!'}), 200
                return redirect('/dashboard')

        except Exception as erro:
            logger.exception('Erro ao realizar login')
            return responder_erro_login('Erro interno do servidor.', 500)
    else:
        if session.get('usuario_id'):
            return redirect('/dashboard')
        
        return render_template('clientes/login.html')


# Valida os dados do formulário, registra um cliente e inicia sua sessão.
@cliente_routes.route('/cadastro', methods=['GET', 'POST'])
def pagina_cadastro():
    if request.method == 'POST':
        try:
            dados_para_cadastro = json_dict()
            dados_obrigatorios = ['nome', 'email', 'senha', 'whatsapp']

            if not all(dados in dados_para_cadastro for dados in dados_obrigatorios):
                return jsonify({'erro': 'Faltam campos obrigatórios'}), 400
            if any(not isinstance(dados_para_cadastro[campo], str) for campo in dados_obrigatorios):
                return jsonify({'erro': 'Confira os dados informados.'}), 400

            nome = dados_para_cadastro['nome'].strip()
            email = dados_para_cadastro['email'].strip().lower()
            whatsapp = dados_para_cadastro['whatsapp'].strip()
            senha = dados_para_cadastro['senha']
            if (not re.fullmatch(r'[A-Za-zÀ-ÿ\s]{3,150}', nome)
                    or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email)
                    or len(email) > 100 or not re.fullmatch(r'\d{11}', whatsapp)
                    or not senha_forte(senha)):
                return jsonify({'erro': 'Confira nome, email, WhatsApp e requisitos da senha.'}), 400

            # Evita cadastrar um endereço de email ou WhatsApp já usado por outra conta.
            sql_verifica_email = 'SELECT * FROM usuarios WHERE email = %s'
            email_ja_existe = db.obter_dados(sql_verifica_email, (email,))

            sql_verificar_whatsapp = 'SELECT * FROM usuarios WHERE whatsapp = %s'
            whatsapp_ja_existe = db.obter_dados(
                sql_verificar_whatsapp, (whatsapp,))

            if email_ja_existe:
                return jsonify({'erro': 'Email já cadastrado!'}), 409

            if whatsapp_ja_existe:
                return jsonify({'erro': 'Whatsapp já cadastrado'}), 409

            senha_bytes = senha.encode('utf-8')
            senha_hash = bcrypt.hashpw(senha_bytes, bcrypt.gensalt())

            # Salva a conta usando o hash da senha, nunca a senha original.
            sql_guardar_dados = """
            INSERT INTO usuarios (nome, email, senha, whatsapp)
            VALUES (%s, %s, %s, %s)
            """

            valores = (
                nome,
                email,
                senha_hash,
                whatsapp
            )
            resultado = db.executar_query(sql_guardar_dados, valores)

            if resultado:
                session.clear()
                # Mantém o cliente conectado conforme o prazo permanente configurado no app.
                session.permanent = True
                session['usuario_id'] = resultado
                session['usuario_nome'] = nome
                session['whatsapp'] = whatsapp
                return jsonify({'mensagem': 'Cadastro concluido com sucesso!'}), 200
            else:
                return jsonify({'erro': 'Cadastro não finalizado!'}), 500

        except Exception as erro:
            logger.exception('Erro ao cadastrar usuário')
            return jsonify({'erro': 'Erro interno do servidor.'}), 500
    else:
        return render_template('clientes/cadastro.html')


# Inicia a recuperação de senha e envia um código temporário ao email informado.
@cliente_routes.route('/recuperacao-de-senha', methods=['GET', 'POST'])
def pagina_recuperar_senha():
    # Limpa os dados antigos de recuperação ao abrir o formulário.
    if request.method == 'GET':
        session.pop('email_recuperacao', None)
        session.pop('codigo_recuperacao_validado', None)
    if request.method == 'POST':
        try:
            dados_recebidos = json_dict()

            if (not isinstance(dados_recebidos.get('email'), str)
                    or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', dados_recebidos['email'].strip())):
                return jsonify({'erro': 'Precisa preencher campo de email para receber o código!'}), 400

            email = dados_recebidos['email'].strip().lower()
            session.pop('email_recuperacao', None)
            session.pop('codigo_recuperacao_validado', None)
            verifica_email = 'SELECT * FROM usuarios WHERE email = %s'
            email_nao_cadastrado = db.obter_dados(
                verifica_email, (email,))

            if not email_nao_cadastrado:
                return jsonify({'mensagem': 'Se o email estiver cadastrado, enviaremos um código.'}), 200
            else:
                # Gera o código, define sua expiração e prepara o hash que será salvo no banco.
                codigo = str(secrets.randbelow(900000) + 100000)
                expiracao = agora_brasilia() + timedelta(minutes=10)
                codigo_hash = hmac.new(
                    current_app.secret_key.encode('utf-8'),
                    codigo.encode('utf-8'),
                    hashlib.sha256
                ).hexdigest()

                salvar_codigo = 'UPDATE usuarios SET codigo_recuperacao = %s, codigo_expiracao = %s WHERE email = %s'
                resultado = db.executar_query(
                    salvar_codigo, (codigo_hash, expiracao, email))

                # Envia o código somente depois de salvá-lo e registra o estado da recuperação.
                if resultado:
                    enviado = enviar_email(email, codigo)
                    if enviado:
                        session['email_recuperacao'] = email
                    else:
                        logger.error(
                            'O serviço de email não confirmou o envio do código de recuperação.')
                    return jsonify({'mensagem': 'Se o email estiver cadastrado, enviaremos um código.'}), 200
                else:
                    logger.error(
                        'Nenhuma linha foi atualizada ao iniciar recuperação de senha.')
                    return jsonify({'mensagem': 'Se o email estiver cadastrado, enviaremos um código.'}), 200

        except Exception as erro:
            logger.exception('Erro ao iniciar recuperação de senha')
            return jsonify({'erro': 'Erro interno do servidor.'}), 500
    return render_template('clientes/recuperacao-de-senha.html')


# Confere o código enviado por email e marca a recuperação como validada na sessão.
@cliente_routes.route('/validar-codigo', methods=['POST'])
@limiter.limit(
    '5 per minute',
    methods=['POST'],
    deduct_when=lambda resposta: resposta.status_code == 400
)
def validar_codigo():
    try:
        email = session.get('email_recuperacao')
        if not email:
            return jsonify({'erro': 'Sessão expirada, solicite o código novamente'}), 400

        codigo_recebido = json_dict()

        codigo = codigo_recebido.get('codigo')
        if not isinstance(codigo, str) or not re.fullmatch(r'\d{6}', codigo):
            return jsonify({'erro': 'Precisa informar o código enviado para seu email!'}), 400

        verificar_codigo = 'SELECT codigo_recuperacao, codigo_expiracao FROM usuarios WHERE email = %s'
        resultado = db.obter_dados(verificar_codigo, (email,))

        if not resultado or not resultado[0]['codigo_recuperacao']:
            return jsonify({'erro': 'Código inválido ou expirado.'}), 400

        codigo_banco_de_dados = str(resultado[0]['codigo_recuperacao'])
        codigo_hash = hmac.new(
            current_app.secret_key.encode('utf-8'),
            codigo.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        # Compara o código recebido com o hash armazenado e verifica sua expiração.
        codigo_valido = hmac.compare_digest(codigo_banco_de_dados, codigo_hash)
        if len(codigo_banco_de_dados) == 6:
            codigo_valido = codigo_valido or hmac.compare_digest(
                codigo_banco_de_dados, codigo
            )

        if codigo_valido:
            expiracao = resultado[0]['codigo_expiracao']
            if agora_brasilia() < expiracao:
                # Invalida o código depois do uso para impedir uma segunda validação.
                deleta_codigo = 'UPDATE usuarios SET codigo_recuperacao = NULL, codigo_expiracao = NULL WHERE email = %s'
                db.executar_query(deleta_codigo, (email,))
                session['codigo_recuperacao_validado'] = True
                return jsonify({'mensagem': 'Código válido!'}), 200
            else:
                # Apaga código expirado e dados de recuperação da sessão.
                deleta_codigo = 'UPDATE usuarios SET codigo_recuperacao = NULL, codigo_expiracao = NULL WHERE email = %s'
                db.executar_query(deleta_codigo, (email,))
                session.pop('email_recuperacao', None)
                session.pop('codigo_recuperacao_validado', None)
                return jsonify({'erro': 'Código expirado!'}), 400
        else:
            return jsonify({'erro': 'Código inválido ou expirado.'}), 400
    except Exception as erro:
        logger.exception('Erro ao validar código de recuperação')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Salva a nova senha somente após validar o código de recuperação.
@cliente_routes.route('/criar-senha', methods=['GET', 'POST'])
def pagina_criar_senha():
    if request.method == 'POST':
        try:
            email = session.get('email_recuperacao')
            if not email or not session.get('codigo_recuperacao_validado'):
                return jsonify({'erro': 'Sessão expirada, solicite o código novamente!'}), 400
            nova_senha = json_dict()

            senha = nova_senha.get('senha')
            if not senha_forte(senha):
                return jsonify({'erro': 'A senha precisa ter 8 caracteres, maiúscula, minúscula, número e símbolo, sem espaços.'}), 400

            senha_bytes = senha.encode('utf-8')
            senha_hash = bcrypt.hashpw(senha_bytes, bcrypt.gensalt())

            # Atualiza a conta com o novo hash da senha.
            atualiza_senha = 'UPDATE usuarios SET senha = %s WHERE email = %s'
            resultado = db.executar_query(atualiza_senha, (senha_hash, email,))

            if resultado:
                # Limpa os dados de recuperação após concluir a redefinição da senha.
                session.clear()
                # Marca a sessão limpa como persistente; esta rota não autentica o cliente.
                session.permanent = True
                return jsonify({'mensagem': 'Sua senha foi redefinida com sucesso!'}), 200

            else:
                return jsonify({'erro': 'Erro ao criar sua nova senha!'}), 400
        except Exception as erro:
            logger.exception('Erro ao redefinir senha')
            return jsonify({'erro': 'Erro interno do servidor.'}), 500
    else:
            # Só permite abrir o formulário se o código já tiver sido validado.
        if not session.get('email_recuperacao') or not session.get('codigo_recuperacao_validado'):
            return redirect('/recuperacao-de-senha')
        return render_template('clientes/criar-senha.html')


# Protege o dashboard e redireciona clientes sem sessão para o login.
@cliente_routes.route('/dashboard')
def pagina_dashboard():
    if not session.get('usuario_id'):
        return redirect('/')
    return render_template('clientes/dashboard.html')


# Exibe o formulário de agendamento e valida/salva as solicitações dos clientes.
@cliente_routes.route('/agendamentos', methods=['GET', 'POST'])
def pagina_agendamentos():
    if request.method == 'POST':
        try:
            # Exige uma sessão de cliente antes de aceitar um novo agendamento.
            usuario_id = session.get('usuario_id')
            if not usuario_id:
                return jsonify({'erro': 'Faça login para agendar!'}), 401

            dados_agendamento = json_dict()
            dados_obrigatorios = ['nome_cliente', 'whatsapp', 'corte_nome',
                                  'corte_descricao', 'tempo_corte', 'corte_preco', 'data_hora', 'barbeiro']

            if not all(dados in dados_agendamento for dados in dados_obrigatorios):
                return jsonify({'erro': 'Dados faltando!'}), 400
            if any(not isinstance(dados_agendamento[campo], str) for campo in
                   ('nome_cliente', 'whatsapp', 'corte_nome', 'data_hora', 'barbeiro')):
                return jsonify({'erro': 'Confira os dados do agendamento.'}), 400

            # Valida os dados do cliente, o serviço, o barbeiro e a observação.
            nome_cliente = dados_agendamento['nome_cliente'].strip()
            whatsapp = dados_agendamento['whatsapp'].strip()
            servico = SERVICOS.get(dados_agendamento['corte_nome'])
            barbeiro = dados_agendamento['barbeiro']
            observacao = dados_agendamento.get('observacao', '')
            if (not re.fullmatch(r'.{3,150}', nome_cliente)
                    or not re.fullmatch(r'\d{11}', whatsapp)
                    or not servico or barbeiro not in BARBEIROS.values()
                    or not isinstance(observacao, str) or len(observacao) > 500):
                return jsonify({'erro': 'Confira nome, WhatsApp, serviço, barbeiro e observação.'}), 400

            fuso_brasilia = pytz.timezone('America/Sao_Paulo')
            agora = datetime.now(fuso_brasilia)

            data_hora = datetime.strptime(
                dados_agendamento['data_hora'], '%Y-%m-%d %H:%M:%S')
            data_hora = fuso_brasilia.localize(data_hora)

            if agora > data_hora:
                return jsonify({'erro': 'Não é possível agendar para datas/horários passados!'}), 400

            # Calcula preço, duração e horário final do serviço selecionado.
            descricao, minutos, preco = servico
            horas = minutos // 60
            minutos_restantes = minutos % 60
            tempo_formatado = f'{horas:02d}:{minutos_restantes:02d}:00'
            fim_corte = data_hora + timedelta(minutes=minutos)

            regra_dia = config_dias.get(data_hora.weekday())
            if not regra_dia or data_hora.strftime('%H:%M') not in gerar_grade_horarios(data_hora.date()):
                return jsonify({'erro': 'Horário fora do expediente.'}), 400
            # fim_expediente = fuso_brasilia.localize(datetime.combine(
            #     data_hora.date(),
            #     datetime.strptime(regra_dia[1], '%H:%M').time()
            # ))
            # if fim_corte > fim_expediente:
            #     return jsonify({'erro': 'O serviço ultrapassa o horário de fechamento.'}), 400

            # Verifica se o horário se sobrepõe a outro atendimento ativo do barbeiro.
            horario_barbeiro = "SELECT * FROM agendamentos " \
                "WHERE barbeiro = %s " \
                "AND status <> 'cancelado' " \
                "AND %s < DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND) " \
                "AND %s > data_hora"
            resultado = db.obter_dados(
                horario_barbeiro, (barbeiro, data_hora, fim_corte,))
            if resultado:
                return jsonify({'erro': 'Horário ocupado'}), 409
            else:
                # Salva o agendamento e tenta notificar o painel após a confirmação no banco.
                sql_agendar = """
                INSERT INTO agendamentos(usuario_id, nome_cliente, whatsapp, corte_nome, corte_descricao, tempo_corte, corte_preco, barbeiro, data_hora, observacao)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                valores = (
                    usuario_id,
                    nome_cliente,
                    whatsapp,
                    dados_agendamento['corte_nome'],
                    descricao,
                    tempo_formatado,
                    preco,
                    barbeiro,
                    data_hora,
                    observacao or None
                )
                agendar = db.executar_query(sql_agendar, valores)
                if agendar:
                    try:
                        enviar_notificacao_novo_agendamento()
                    except Exception:
                        logger.exception(
                            'Agendamento salvo, mas houve erro ao iniciar a notificação push.'
                        )
                    return jsonify({'mensagem': 'Agendamento realizado com sucesso!', 'id': agendar}), 200

                else:
                    return jsonify({'erro': 'Agendamento não finalizado!'}), 400

        except ValueError:
            return jsonify({'erro': 'Data ou horário inválido.'}), 400
        except Exception as erro:
            logger.exception('Erro ao criar agendamento')
            return jsonify({'erro': 'Erro interno do servidor.'}), 500
    else:
        # Exige login também quando o cliente abre a página do formulário.
        if not session.get('usuario_id'):
            return redirect('/')
        return render_template('clientes/agendamentos.html',
                               hoje=agora_brasilia().strftime('%Y-%m-%d'))


# Retorna os horários livres para o barbeiro, data e duração informados.
@cliente_routes.route('/consulta-horarios', methods=['GET'])
def consultar_horarios():
    try:
        barbeiro = request.args.get('barbeiro')
        data_str = request.args.get('data')
        duracao = request.args.get('duracao')
        if barbeiro not in BARBEIROS:
            return jsonify({'erro': 'Selecione um barbeiro válido.'}), 400
        if not data_str or not duracao or not duracao.isdigit() or int(duracao) <= 0:
            return jsonify({'erro': 'Data e duração são obrigatórias.'}), 400

        # Rejeita datas passadas e remove horários que já passaram no dia atual.
        data = datetime.strptime(data_str, '%Y-%m-%d')
        fuso_brasilia = pytz.timezone('America/Sao_Paulo')
        agora = datetime.now(fuso_brasilia)
        if data.date() < agora.date():
            return jsonify({'erro': 'A data escolhida já passou.'}), 400

        livres = horarios_livres(BARBEIROS[barbeiro], data, duracao)
        if data.date() == agora.date():
            livres = [
                horario for horario in livres
                if datetime.strptime(horario, '%H:%M').time() > agora.time().replace(tzinfo=None)
            ]
        if not livres:
            return jsonify({'erro': 'Não há horários disponíveis neste dia.'}), 404
        else:
            return jsonify({'horarios': livres}), 200

    except Exception as erro:
        # Retorna erros de formato ao cliente e registra falhas inesperadas no servidor.
        if isinstance(erro, ValueError):
            return jsonify({'erro': 'Data ou duração inválida.'}), 400
        logger.exception('Erro ao consultar horários')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Exibe a confirmação apenas se o agendamento pertencer ao cliente da sessão.
@cliente_routes.route('/confirmacao', methods=['GET'])
def confirmacao():
    try:
        agendamento_id = request.args.get('id')
        id_confirmacao = 'SELECT * FROM agendamentos WHERE id = %s AND usuario_id = %s'

        resultado = db.obter_dados(
            id_confirmacao, (agendamento_id, session.get('usuario_id')))

        if not resultado:
            return redirect('/meus-agendamentos')

        return render_template('clientes/confirmacao.html', agendamento=resultado[0])
    except Exception as erro:
        logger.exception('Erro ao abrir confirmação do agendamento')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Lista os agendamentos do cliente e prepara status e duração para exibição.
@cliente_routes.route('/meus-agendamentos', methods=['GET'])
def meus_agendamentos():
    try:
        id_usuario = session.get('usuario_id')
        if not id_usuario:
            return redirect('/')

        agora = agora_brasilia()
        agendamentos = '''
        SELECT * FROM agendamentos
        WHERE usuario_id = %s
        AND data_hora >= %s
        ORDER BY (status = 'cancelado' OR DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND) < %s), data_hora ASC
        '''
        resultado = db.obter_dados(
            agendamentos, (id_usuario, agora - timedelta(days=30), agora)
        )

        # Calcula o estado atual e formata a duração de cada agendamento.
        for ag in resultado:
            fim = ag['data_hora'] + ag['tempo_corte']
            if ag['status'] == 'cancelado':
                ag['status_calculado'] = 'cancelado'
            elif ag['status'] == 'concluido':
                ag['status_calculado'] = 'concluido'
            elif agora < ag['data_hora']:
                ag['status_calculado'] = 'aguardando'
            elif agora < fim:
                ag['status_calculado'] = 'atendimento'
            else:
                ag['status_calculado'] = 'concluido'

            total = int(ag['tempo_corte'].total_seconds())
            horas = total // 3600
            minutos = (total % 3600) // 60
            if horas > 0 and minutos > 0:
                tempo_formatado = f'{horas}h {minutos:02d}min'
            elif horas > 0 and minutos == 0:
                tempo_formatado = f'{horas:01d}h'
            elif horas == 0:
                tempo_formatado = f'{minutos:02d}min'
            ag['tempo_formatado'] = tempo_formatado

        return render_template('clientes/meus-agendamentos.html', agendamento=resultado)

    except Exception as erro:
        logger.exception('Erro ao listar agendamentos do cliente')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Cancela um agendamento do próprio cliente enquanto ele ainda pode ser cancelado.
@cliente_routes.route('/cancelar-agendamento', methods=['POST'])
def cancelar_agendamento():
    try:
        usuario_id = session.get('usuario_id')
        if not usuario_id:
            return jsonify({'erro': 'Faça login para cancelar o agendamento.'}), 401

        PRAZO_CANCELAMENTO = timedelta(minutes=0)
        dados = json_dict()
        try:
            agendamento_id = int(dados.get('id'))
        except (TypeError, ValueError):
            return jsonify({'erro': 'Agendamento inválido.'}), 400

        hora_agendamento = '''
        SELECT data_hora, status
        FROM agendamentos
        WHERE id = %s AND usuario_id = %s
        '''
        resultado = db.obter_dados(
            hora_agendamento, (agendamento_id, usuario_id,))

        if not resultado:
            return jsonify({'erro': 'Agendamento não encontrado'}), 404

        # Confirma que o agendamento continua aguardando e dentro do prazo permitido.
        status = resultado[0]['status']
        data_hora = resultado[0]['data_hora']
        agora = agora_brasilia()
        if agora >= data_hora - PRAZO_CANCELAMENTO or status != 'aguardando':
            return jsonify({'erro': 'Este agendamento não pode mais ser cancelado!'}), 400

        sql_guardar_dados = """
        UPDATE agendamentos
        SET status = 'cancelado'
        WHERE id = %s AND usuario_id = %s
        AND status = 'aguardando' AND data_hora > %s
        """
        resultado_sql = db.executar_query(
            sql_guardar_dados, (agendamento_id, usuario_id,
                                agora + PRAZO_CANCELAMENTO)
        )

        if resultado_sql:
            return jsonify({'mensagem': 'Agendamento cancelado com sucesso!'})
        return jsonify({'erro': 'O agendamento mudou de estado e não pôde ser cancelado.'}), 409

    except Exception as erro:
        logger.exception('Erro ao cancelar agendamento do cliente')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Renderiza o fragmento de rodapé usado pelas páginas de clientes.
@cliente_routes.route('/footer')
def pagina_footer():
    return render_template('clientes/footer.html')
