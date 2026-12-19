from flask import Blueprint, abort, app, render_template, request, jsonify, session, redirect, url_for
from app.models import db
from app.agenda_service import BARBEIROS, SERVICOS, config_dias, gerar_grade_horarios
from app import limiter
from mysql.connector.errors import IntegrityError
from datetime import datetime, timedelta
import pytz
import bcrypt
import logging
import re
from urllib.parse import urlsplit
from app.push_service import (
    PushConfigurationError,
    enviar_notificacao_novo_agendamento,
    hash_endpoint,
    obter_configuracao_vapid
)

adm_routes = Blueprint('adm', __name__)
logger = logging.getLogger(__name__)


# Confirma no banco se a sessão atual pertence a uma conta com perfil de dono.
def usuario_eh_dono():
    usuario_id = session.get('usuario_id')
    if not usuario_id:
        return False
    resultado = db.obter_dados(
        'SELECT tipo FROM usuarios WHERE id = %s', (usuario_id,))
    return bool(resultado) and resultado[0]['tipo'] == 'dono'


# Lê o JSON da requisição e devolve um dicionário vazio se o conteúdo não for válido.
def json_dict():
    dados = request.get_json(silent=True)
    return dados if isinstance(dados, dict) else {}


# Avisa quando o limite de tentativas do painel é atingido.
@adm_routes.errorhandler(429)
def limite_tentativas_login(_erro):
    return jsonify({
        'erro': 'Muitas tentativas de login. Aguarde um minuto e tente novamente.'
    }), 429


# Entrega a chave pública VAPID somente a um dono autenticado.
@adm_routes.route('/push/public-key')
def push_public_key():
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401
    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    try:
        chave_publica, _, _ = obter_configuracao_vapid()
    except PushConfigurationError as erro:
        return jsonify({
            'erro': str(erro)
        }), 503
    return jsonify({'publicKey': chave_publica})


# Registra ou atualiza no banco a inscrição push do aparelho autenticado do dono.
@adm_routes.route('/push/subscribe', methods=['POST'])
def push_subscribe():
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401
    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    dados = json_dict()
    endpoint = dados.get('endpoint')
    chaves = dados.get('keys')

    # Confere o formato e os limites dos dados antes de armazenar a inscrição.
    if not isinstance(endpoint, str) or not isinstance(chaves, dict):
        return jsonify({'erro': 'Dados de inscrição inválidos.'}), 400

    p256dh = chaves.get('p256dh')
    auth = chaves.get('auth')

    if (len(endpoint) > 2048
            or not isinstance(p256dh, str) or not p256dh or len(p256dh) > 255
            or not isinstance(auth, str) or not auth or len(auth) > 255):
        return jsonify({'erro': 'Dados de inscrição inválidos.'}), 400

    try:
        url_endpoint = urlsplit(endpoint)
    except ValueError:
        return jsonify({'erro': 'Endereço de inscrição inválido.'}), 400

    if url_endpoint.scheme != 'https' or not url_endpoint.hostname:
        return jsonify({'erro': 'Endereço de inscrição inválido.'}), 400

    # Usa o hash do endpoint como chave única para atualizar inscrições repetidas.
    db.executar_query(
        '''
        INSERT INTO barber_push_subscriptions
            (endpoint_hash, endpoint, p256dh, auth)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            endpoint = VALUES(endpoint),
            p256dh = VALUES(p256dh),
            auth = VALUES(auth)
        ''',
        (hash_endpoint(endpoint), endpoint, p256dh, auth)
    )
    return jsonify({'ok': True}), 201


# Remove do banco a inscrição push do aparelho que pediu para desativar notificações.
@adm_routes.route('/push/unsubscribe', methods=['POST'])
def push_unsubscribe():
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401
    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    endpoint = json_dict().get('endpoint')
    if not isinstance(endpoint, str) or len(endpoint) > 2048:
        return jsonify({'erro': 'Endereço de inscrição inválido.'}), 400

    db.executar_query(
        'DELETE FROM barber_push_subscriptions WHERE endpoint_hash = %s',
        (hash_endpoint(endpoint),)
    )

    return jsonify({'ok': True}), 200


# Exibe o formulário de entrada do painel e encerra qualquer sessão anterior.
@adm_routes.route('/login-adm')
def login_painel_pagina():
    session.clear()

    return render_template('painel/login-painel.html')


# Encerra a sessão do painel do proprietário.
@adm_routes.route('/logout-adm', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'ok': True}), 200


# Valida as credenciais e inicia uma sessão para uma conta com perfil de dono.
@adm_routes.route('/login-painel', methods=['POST'])
# Conta até cinco tentativas de login malsucedidas por minuto.
@limiter.limit(
    '5 per minute',
    methods=['POST'],
    deduct_when=lambda resposta: resposta.status_code == 401
)
def login_painel():
    try:
        dados_recebidos = json_dict()
        email = dados_recebidos.get('email')
        senha = dados_recebidos.get('senha')

        if (not isinstance(email, str) or not isinstance(senha, str) or not email or not senha):
            return jsonify({'erro': 'Preencha todos os dados'}), 400

        email = email.strip().lower()
        verifica_email = 'SELECT id, senha, tipo FROM usuarios WHERE email = %s'
        resultado = db.obter_dados(verifica_email, (email,))

        if not resultado:
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        usuario = resultado[0]

        senha_bytes = dados_recebidos['senha'].encode('utf-8')
        senha_hash_banco = resultado[0]['senha']
        senha_correta = bcrypt.checkpw(
            senha_bytes, senha_hash_banco.encode('utf-8'))

        if not senha_correta:
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        if usuario['tipo'] != 'dono':
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        session.clear()
        # Mantém a sessão do painel persistente pelo prazo configurado no aplicativo.
        session.permanent = True
        session['usuario_id'] = usuario['id']

        return jsonify({'ok': True}), 200

    except Exception:
        logger.exception('Erro ao realizar login administrativo')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Monta o painel com agendamentos, indicadores, busca e clientes paginados.
@adm_routes.route('/painel')
def painel_dashboard():
    # Exige sessão e perfil de dono antes de consultar informações administrativas.
    if not session.get('usuario_id'):
        return redirect(url_for('adm.login_painel_pagina'))

    if not usuario_eh_dono():
        abort(403)

    fuso_brasilia = pytz.timezone('America/Sao_Paulo')
    hoje = datetime.now(fuso_brasilia).date()
    data_atual = datetime.now(fuso_brasilia).strftime('%d/%m/%Y')
    agora = datetime.now(fuso_brasilia).replace(tzinfo=None)

    data_recebida = request.args.get('data')
    barbeiro_id = request.args.get('barbeiro')
    termo_busca = request.args.get('busca_cliente', '').strip()

    try:
        data_filtro = (datetime.strptime(
            data_recebida, '%Y-%m-%d').date() if data_recebida else hoje)
    except ValueError:
        abort(400)

    if barbeiro_id and barbeiro_id not in BARBEIROS:
        abort(400)
    barbeiro_nome = BARBEIROS.get(barbeiro_id) if barbeiro_id else None

    # Busca os dados do dono e os agendamentos correspondentes aos filtros escolhidos.
    nome_usuario = '''
    SELECT nome
    FROM usuarios
    WHERE id = %s
    '''
    resultado_nome = db.obter_dados(nome_usuario, (session['usuario_id'],))
    nome_usuario = resultado_nome[0]['nome'] if resultado_nome else None

    agendamentos = '''
    SELECT id, nome_cliente, whatsapp, corte_nome, observacao, tempo_corte,
           corte_preco, barbeiro, data_hora, status
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    '''

    valores_agendamentos = [data_filtro]
    data_referencia = data_filtro if data_filtro else hoje

    if barbeiro_nome:
        agendamentos += ' AND barbeiro = %s'
        valores_agendamentos.append(barbeiro_nome)

    agendamentos += ' ORDER BY data_hora'
    resultado = db.obter_dados(agendamentos, valores_agendamentos)

    # Calcula o status exibido com base no horário atual sem alterar o status salvo.
    for agendamento in resultado:
        agendamento['status_banco'] = agendamento['status']
        if agendamento['status_banco'] not in ('cancelado', 'concluido'):
            fim = agendamento['data_hora'] + agendamento['tempo_corte']
            if agora >= fim:
                agendamento['status'] = 'concluido'
            elif agora >= agendamento['data_hora']:
                agendamento['status'] = 'atendimento'
            else:
                agendamento['status'] = 'aguardando'

    # Calcula os totais e o faturamento previsto para a data selecionada.
    ag_hoje = '''
    SELECT COUNT(*) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    '''
    resultado_total_agendamentos = db.obter_dados(ag_hoje, (hoje,))
    total_agendamentos = resultado_total_agendamentos[0]['total']

    agendamentos_concluidos = '''
    SELECT COUNT(*) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    AND (
        status = 'concluido'
        OR (
            status IN ('aguardando', 'atendimento')
            AND DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND) <= %s
        )
    )
    '''
    busca_total_concluidos = db.obter_dados(
        agendamentos_concluidos, (hoje, agora))
    total_concluidos = busca_total_concluidos[0]['total']

    agendamentos_cancelados = '''
    SELECT COUNT(*) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s AND status = 'cancelado'
    '''

    busca_agendamentos_cancelados = db.obter_dados(
        agendamentos_cancelados, (data_referencia,))
    total_cancelados = busca_agendamentos_cancelados[0]['total']

    faturamento_previsto = '''
    SELECT COALESCE(SUM(corte_preco), 0) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s 
        AND status <> 'cancelado'
    '''

    busca_faturamento_previsto = db.obter_dados(
        faturamento_previsto, (data_referencia,))
    total_previsto = busca_faturamento_previsto[0]['total']

    proximo_cliente = '''
    SELECT nome_cliente, data_hora, barbeiro
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    AND data_hora >= %s
    AND status NOT IN ('cancelado', 'concluido', 'atendimento')
    ORDER BY data_hora
    '''
    buscar_proximos_clientes = db.obter_dados(proximo_cliente, (hoje, agora))

    # Monta um filtro opcional por nome ou WhatsApp para localizar clientes.
    filtro_clientes = ''
    valores_busca = []
    if termo_busca:
        telefone_busca = re.sub(r'\D', '', termo_busca) or termo_busca
        filtro_clientes = '''
        AND (
            usuarios.nome LIKE %s
            OR usuarios.whatsapp LIKE %s
        )
        '''
        valores_busca.extend((
            f'%{termo_busca}%',
            f'%{telefone_busca}%'
        ))

    consulta_total_clientes = '''
    SELECT COUNT(*) AS total
    FROM usuarios
    WHERE usuarios.tipo = 'cliente'
    ''' + filtro_clientes
    total_clientes = db.obter_dados(
        consulta_total_clientes, valores_busca
    )[0]['total']

    # Limita a lista de clientes a páginas para evitar carregar todos de uma vez.
    por_pagina = 20
    pagina_solicitada = max(request.args.get('pagina', 1, type=int), 1)
    total_paginas = max(1, (total_clientes + por_pagina - 1) // por_pagina)
    pagina_atual = min(pagina_solicitada, total_paginas)
    offset = (pagina_atual - 1) * por_pagina

    lista_clientes = '''
    SELECT
        usuarios.id,
        usuarios.nome,
        usuarios.email,
        usuarios.whatsapp,
        COUNT(agendamentos.id) AS total_agendamentos,
        COALESCE(MAX(agendamentos.data_hora), 'Sem agendamentos') AS ultima_visita
    FROM usuarios
    LEFT JOIN agendamentos
        ON usuarios.id = agendamentos.usuario_id
        AND (
            agendamentos.status = 'concluido'
            OR (
                agendamentos.status IN ('aguardando', 'atendimento')
                AND DATE_ADD(agendamentos.data_hora, INTERVAL agendamentos.tempo_corte HOUR_SECOND) <= %s
            )
        )
    WHERE usuarios.tipo = 'cliente'
    ''' + filtro_clientes + '''
    GROUP BY
        usuarios.id,
        usuarios.nome,
        usuarios.email,
        usuarios.whatsapp
    ORDER BY usuarios.nome, usuarios.id
    LIMIT %s OFFSET %s
    '''
    valores_clientes = [agora, *valores_busca, por_pagina, offset]
    buscar_dados_clientes = db.obter_dados(lista_clientes, valores_clientes)

    novos_clientes_mes = '''
    SELECT COUNT(*) AS total_novos_clientes
    FROM usuarios
    WHERE tipo = 'cliente'
    AND DATE_FORMAT(data_criacao, '%Y-%m') = DATE_FORMAT(%s, '%Y-%m')
    '''
    buscar_novos_clientes_mes = db.obter_dados(
        novos_clientes_mes, (data_referencia,))
    total_novos_clientes = buscar_novos_clientes_mes[0]['total_novos_clientes']

    # Envia ao template os dados, totais e filtros necessários para renderizar o painel.
    return render_template('painel/painel.html',
                           nome_usuario=nome_usuario,
                           barbearias=BARBEIROS,
                           agendamentos=resultado,
                           data_filtro=data_filtro,
                           barbeiro_filtro=barbeiro_nome,
                           total_agendamentos=total_agendamentos,
                           total_concluidos=total_concluidos,
                           total_cancelados=total_cancelados,
                           faturamento_previsto=total_previsto,
                           proximo_cliente=buscar_proximos_clientes,
                           usuarios=buscar_dados_clientes,
                           clientes_busca=termo_busca,
                           pagina_atual=pagina_atual,
                           total_paginas=total_paginas,
                           total_clientes=total_clientes,
                           data_hoje=data_atual,
                           total_novos_clientes=total_novos_clientes,
                           )


# Atualiza nome e WhatsApp de um cliente após validar o acesso e os dados recebidos.
@adm_routes.route('/adm-editar-cliente', methods=['POST'])
def editar_cliente():
    try:
        if not session.get('usuario_id'):
            return jsonify({'erro': 'Sessão expirada.'}), 401

        if not usuario_eh_dono():
            return jsonify({'erro': 'Acesso negado'}), 403

        # Valida identificador, nome e telefone antes de consultar ou editar o cliente.
        dados = json_dict()

        cliente_id = dados.get('id')
        nome = dados.get('nome')
        whatsapp = dados.get('whatsapp')

        if isinstance(cliente_id, bool):
            return jsonify({'erro': 'Cliente inválido.'}), 400

        try:
            cliente_id = int(cliente_id)
        except (TypeError, ValueError):
            return jsonify({'erro': 'cliente inválido.'}), 400

        if not isinstance(nome, str) or not isinstance(whatsapp, str):
            return jsonify({'erro': 'Preencha todos os dados.'}), 400

        nome = nome.strip()
        whatsapp = whatsapp.strip()

        if (not re.fullmatch(r'.{3,150}', nome)
                or not re.fullmatch(r'\d{11}', whatsapp)):
            return jsonify({'erro': 'Preencha todos os dados.'}), 400

        verificar_cliente = 'SELECT id, tipo FROM usuarios WHERE id = %s'
        resultado = db.obter_dados(verificar_cliente, (cliente_id,))

        if not resultado:
            return jsonify({'erro': 'Cliente não encontrado.'}), 404

        usuario = resultado[0]

        if usuario['tipo'] != 'cliente':
            return jsonify({'erro': 'Este usuário não é um cliente.'}), 400

        whatsapp_existente = db.obter_dados(
            '''
            SELECT id
            FROM usuarios
            WHERE whatsapp = %s AND id <> %s
            LIMIT 1
            ''',
            (whatsapp, cliente_id)
        )
        if whatsapp_existente:
            return jsonify({'erro': 'Este WhatsApp já está cadastrado.'}), 409

        # Atualiza apenas registros que continuam identificados como clientes.
        atualizar_cliente = '''
        UPDATE usuarios
        SET nome = %s, whatsapp = %s
        WHERE id = %s AND tipo = 'cliente'
        '''
        try:
            resultado_sql = db.executar_query(
                atualizar_cliente,
                (nome, whatsapp, cliente_id)
            )
        except IntegrityError as erro:
            if erro.errno == 1062:
                return jsonify({'erro': 'Este WhatsApp já está cadastrado.'}), 409
            raise

        if not resultado_sql:
            cliente_ainda_existe = db.obter_dados(
                verificar_cliente, (cliente_id,)
            )
            if not cliente_ainda_existe:
                return jsonify({'erro': 'Cliente não encontrado.'}), 404
        return jsonify({'mensagem': 'Cliente atualizado com sucesso.'}), 200

    except Exception as erro:
        logger.exception('Erro ao editar cliente')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Cancela pelo painel um agendamento que ainda esteja aguardando atendimento.
@adm_routes.route('/adm-cancelar-agendamento', methods=['POST'])
def cancelar_agendamento():

    # Exige uma sessão válida e o perfil de dono para alterar agendamentos.
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401

    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    try:
        agora = datetime.now(
            pytz.timezone('America/Sao_Paulo')
        ).replace(tzinfo=None)
        dados = json_dict()
        agendamento_id = dados.get('id')

        if isinstance(agendamento_id, bool):
            return jsonify({'erro': 'Agendamento não informado'}), 400
        try:
            agendamento_id = int(agendamento_id)
        except (TypeError, ValueError):
            return jsonify({'erro': 'Agendamento inválido.'}), 400

        hora_agendamento = '''
        SELECT status
        FROM agendamentos
        WHERE id = %s
        '''

        resultado = db.obter_dados(hora_agendamento, (agendamento_id,))

        if not resultado:
            return jsonify({'erro': 'Agendamento não encontrado'}), 404

        # Permite cancelamento somente se o agendamento ainda estiver aguardando.
        status = resultado[0]['status']
        if status != 'aguardando':
            return jsonify({'erro': 'Este agendamento não pode mais ser cancelado!'}), 400

        sql_guardar_dados = '''
        UPDATE agendamentos
        SET status = 'cancelado'
        WHERE id = %s AND status = 'aguardando' AND data_hora > %s
        '''
        resultado_sql = db.executar_query(
            sql_guardar_dados, (agendamento_id, agora))

        if resultado_sql:
            return jsonify({'mensagem': 'Agendamento cancelado com sucesso'}), 200

        return jsonify({'erro': 'O agendamento já começou ou mudou de estado.'}), 409

    except Exception as erro:
        logger.exception('Erro ao cancelar agendamento pelo painel')
        return jsonify({'erro': 'Erro interno do servidor'}), 500


# Cria pelo painel um agendamento de balcão sem associá-lo a uma conta de cliente.
@adm_routes.route('/adm-agendar-balcao', methods=['POST'])
def adm_agendar_balcao():
    # Protege a operação para que somente o proprietário possa agendar pelo balcão.
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401

    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    try:
        # Valida os dados do cliente, o serviço, o barbeiro e a observação.
        dados = json_dict()
        nome_cliente = dados.get('nome_cliente')
        whatsapp_recebido = dados.get('whatsapp')
        barbeiro_id = dados.get('barbeiro_id')
        corte_nome = dados.get('servico_id')
        data = dados.get('data')
        horario = dados.get('horario')
        observacao = dados.get('observacoes', '')

        if not all(isinstance(valor, str) for valor in (
                nome_cliente, whatsapp_recebido, barbeiro_id,
                corte_nome, data, horario, observacao)):
            return jsonify({'erro': 'Preencha os dados do agendamento.'}), 400

        nome_cliente = nome_cliente.strip()
        whatsapp = re.sub(r'\D', '', whatsapp_recebido)
        if not re.fullmatch(r'.{3,150}', nome_cliente):
            return jsonify({'erro': 'Informe o nome do cliente (de 3 a 150 caracteres).'}), 400
        if (not re.fullmatch(r'[0-9\s()+-]+', whatsapp_recebido)
                or not re.fullmatch(r'\d{11}', whatsapp)):
            return jsonify({'erro': 'Informe um WhatsApp com 11 dígitos.'}), 400
        if barbeiro_id not in BARBEIROS or corte_nome not in SERVICOS:
            return jsonify({'erro': 'Selecione um barbeiro e serviço válidos.'}), 400
        if len(observacao) > 500:
            return jsonify({'erro': 'A observação deve ter no máximo 500 caracteres.'}), 400

        data_hora = datetime.strptime(
            f'{data} {horario}:00', '%Y-%m-%d %H:%M:%S'
        )
        fuso_brasilia = pytz.timezone('America/Sao_Paulo')
        agora = datetime.now(fuso_brasilia).replace(tzinfo=None)
        if data_hora <= agora:
            return jsonify({'erro': 'Escolha uma data e horário futuros.'}), 400

        # Confirma que a data e o horário respeitam o expediente da barbearia.
        regra_dia = config_dias.get(data_hora.weekday())
        if not regra_dia or data_hora.strftime('%H:%M') not in gerar_grade_horarios(data_hora.date()):
            return jsonify({'erro': 'Horário fora do expediente.'}), 400

        descricao, minutos, preco = SERVICOS[corte_nome]
        fim_agendamento = data_hora + timedelta(minutes=minutos)
        # fim_expediente = datetime.combine(
        #     data_hora.date(),
        #     datetime.strptime(regra_dia[1], '%H:%M').time()
        # )
        # if fim_agendamento > fim_expediente:
        #     return jsonify({'erro': 'O serviço ultrapassa o horário de fechamento.'}), 400

        barbeiro = BARBEIROS[barbeiro_id]
        # Rejeita intervalos que se sobreponham a outro agendamento ativo.
        conflito = '''
        SELECT id
        FROM agendamentos
        WHERE barbeiro = %s
            AND DATE(data_hora) = %s
            AND status <> 'cancelado'
            AND %s < DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND)
            AND %s > data_hora
        '''
        ocupados = db.obter_dados(
            conflito, (barbeiro, data_hora.date(), data_hora, fim_agendamento)
        )
        if ocupados:
            return jsonify({'erro': 'Este horário já está ocupado.'}), 409

        # Grava o agendamento sem usuário vinculado e envia a notificação ao painel.
        tempo_formatado = f'{minutos // 60:02d}:{minutos % 60:02d}:00'
        inserir_agendamento = '''
        INSERT INTO agendamentos (
            usuario_id, nome_cliente, whatsapp, corte_nome, corte_descricao,
            tempo_corte, corte_preco, barbeiro, data_hora, observacao
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        '''
        agendamento_id = db.executar_query(
            inserir_agendamento,
            (
                None, nome_cliente, whatsapp,
                corte_nome, descricao, tempo_formatado, preco, barbeiro,
                data_hora, observacao or None
            )
        )
        if not agendamento_id:
            return jsonify({'erro': 'Não foi possível criar o agendamento.'}), 500
        try:
            enviar_notificacao_novo_agendamento()
        except Exception:
            logger.exception(
                'Agendamento de balcão salvo, mas houve erro ao iniciar a notificação push.'
            )
        return jsonify({
            'mensagem': 'Agendamento de balcão criado com sucesso.',
            'id': agendamento_id
        }), 201

    except ValueError:
        return jsonify({'erro': 'Data ou horário inválido.'}), 400
    except Exception:
        logger.exception('Erro ao criar agendamento de balcão')
        return jsonify({'erro': 'Erro interno do servidor.'}), 500


# Reúne os indicadores financeiros e de cancelamento do painel para o período escolhido.
@adm_routes.route('/painel-financeiro')
def painel_financeiro():
    # Exige sessão e perfil de dono antes de consultar dados financeiros.
    if not session.get('usuario_id'):
        return redirect(url_for('adm.login_painel_pagina'))

    if not usuario_eh_dono():
        abort(403)

    fuso_brasilia = pytz.timezone('America/Sao_Paulo')
    agora = datetime.now(fuso_brasilia).replace(tzinfo=None)
    ano_atual = agora.year

    try:
        ano = int(request.args.get('ano', ano_atual))
        mes = int(request.args.get('mes', agora.month))
    except (TypeError, ValueError):
        abort(400)

    if ano < 2000 or ano > ano_atual or mes < 1 or mes > 12:
        abort(400)

    # Consulta a evolução de receita e os totais de agendamentos do período.
    inicio_ano = datetime(ano, 1, 1)
    fim_ano = datetime(ano + 1, 1, 1)
    evolucao_mensal = db.obter_dados('''
        SELECT MONTH(data_hora) AS mes,
               COALESCE(SUM(
                   CASE
                       WHEN status = 'concluido'
                           OR (
                               status IN ('aguardando', 'atendimento')
                               AND DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND) <= %s
                           )
                       THEN corte_preco
                       ELSE 0
                   END
               ), 0) AS faturamento
        FROM agendamentos
        WHERE data_hora >= %s AND data_hora < %s
        GROUP BY MONTH(data_hora)
        ORDER BY mes
    ''', (agora, inicio_ano, fim_ano))

    faturamento_meses = [0.0] * 12
    for linha in evolucao_mensal:
        faturamento_meses[linha['mes'] - 1] = float(linha['faturamento'] or 0)

    faturamento_anual = sum(faturamento_meses)
    faturamento_mensal = faturamento_meses[mes - 1]

    resumo_agendamentos = db.obter_dados('''
        SELECT COUNT(*) AS total,
               COALESCE(SUM(status = 'cancelado'), 0) AS cancelados,
               COALESCE(SUM(
                   status = 'concluido'
                   OR (
                       status IN ('aguardando', 'atendimento')
                       AND DATE_ADD(data_hora, INTERVAL tempo_corte HOUR_SECOND) <= %s
                   )
               ), 0) AS concluidos
        FROM agendamentos
    ''', (agora,))[0]

    total_agendamentos = resumo_agendamentos['total']
    total_cancelados = resumo_agendamentos['cancelados']
    total_concluidos = resumo_agendamentos['concluidos']
    percentual_cancelamentos = (
        total_cancelados / total_agendamentos * 100
        if total_agendamentos else 0
    )

    total_clientes = db.obter_dados('''
        SELECT COUNT(*) AS total
        FROM usuarios
        WHERE tipo = 'cliente'
    ''')[0]['total']

    barbeiros_cancelamentos = db.obter_dados('''
        SELECT barbeiro, COUNT(*) AS total_cancelamentos
        FROM agendamentos
        WHERE status = 'cancelado'
          AND barbeiro IS NOT NULL
          AND TRIM(barbeiro) <> ''
        GROUP BY barbeiro
        ORDER BY total_cancelamentos DESC, barbeiro
        LIMIT 5
    ''')

    clientes_cancelamentos = db.obter_dados('''
        SELECT MAX(nome_cliente) AS nome_cliente,
               MAX(whatsapp) AS whatsapp,
               COUNT(*) AS total_cancelamentos
        FROM agendamentos
        WHERE status = 'cancelado'
        GROUP BY COALESCE(
            NULLIF(TRIM(whatsapp), ''),
            CONCAT('nome:', LOWER(TRIM(nome_cliente)))
        )
        ORDER BY total_cancelamentos DESC, nome_cliente
        LIMIT 5
    ''')

    anos_disponiveis = db.obter_dados('''
        SELECT DISTINCT YEAR(data_hora) AS ano
        FROM agendamentos
        WHERE data_hora IS NOT NULL
        ORDER BY ano DESC
    ''')
    anos = sorted(
        {linha['ano'] for linha in anos_disponiveis if linha['ano']}
        | {ano_atual, ano}, reverse=True
    )

    meses = [
        'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
        'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
    ]

    # Formata valores numéricos como moeda brasileira para exibição no painel.
    def formatar_reais(valor):
        return 'R$ ' + f'{valor:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

    # Renderiza o relatório com os valores, listas e filtros selecionados.
    return render_template(
        'painel/financeiro.html',
        ano=ano,
        anos=anos,
        mes=mes,
        meses=meses,
        faturamento_anual=formatar_reais(faturamento_anual),
        faturamento_mensal=formatar_reais(faturamento_mensal),
        faturamento_meses=faturamento_meses,
        total_clientes=total_clientes,
        total_agendamentos=total_agendamentos,
        total_concluidos=total_concluidos,
        total_cancelados=total_cancelados,
        percentual_cancelamentos=percentual_cancelamentos,
        barbeiros_cancelamentos=barbeiros_cancelamentos,
        clientes_cancelamentos=clientes_cancelamentos
    )
