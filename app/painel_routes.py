from flask import Blueprint, abort, render_template, request, jsonify, session, redirect, url_for
from app.models import db
from datetime import date, datetime
import pytz
import bcrypt


adm_routes = Blueprint('adm', __name__)


def usuario_eh_dono():
    usuario_id = session.get('usuario_id')
    if not usuario_id:
        return False
    resultado = db.obter_dados(
        'SELECT tipo FROM usuarios WHERE id = %s', (usuario_id,))
    return bool(resultado) and resultado[0]['tipo'] == 'dono'


@adm_routes.route('/login-adm')
def login_painel_pagina():
    session.clear()

    return render_template('painel/login-painel.html')


@adm_routes.route('/login-painel', methods=['POST'])
def login_painel():
    try:
        # 1) Receber os dados.
        dados_recebidos = request.get_json(silent=True) or {}
        email = dados_recebidos.get('email')
        senha = dados_recebidos.get('senha')

        # 2) Os campos vieram preenchidos e são texto?
        if (not isinstance(email, str) or not isinstance(senha, str) or not email or not senha):
            return jsonify({'erro': 'Preencha todos os dados'}), 400

        # 3) Buscar o usuário pelo e-mail (o WHERE é o que filtra!).
        verifica_email = 'SELECT id, senha, tipo FROM usuarios WHERE email = %s'
        resultado = db.obter_dados(verifica_email, (email,))

        # 4) Achou alguém? Isso vem ANTES de ler a senha.
        if not resultado:
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        # 5) Agora é seguro pegar a primeira (e única) linha.
        usuario = resultado[0]

        # 6) A senha digitada bate com o hash do banco?
        senha_bytes = dados_recebidos['senha'].encode('utf-8')
        senha_hash_banco = resultado[0]['senha']
        senha_correta = bcrypt.checkpw(
            senha_bytes, senha_hash_banco.encode('utf-8'))

        if not senha_correta:
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        # 7) Essa conta é do dono?
        if usuario['tipo'] != 'dono':
            return jsonify({'erro': 'Email ou senha invalido!'}), 401

        # 8) Entregar o crachá (a sessão).
        session.clear()
        session['usuario_id'] = usuario['id']

        # 9) Responder sucesso. O JavaScript redireciona para /painel.
        return jsonify({'ok': True}), 200

    # Mostra o erro no terminal e responde 500
    except Exception as erro:
        print('Erro em /login-painel:', erro)
        return jsonify({'erro': 'Erro interno do servidor'}), 500


@adm_routes.route('/painel')
def painel_dashboard():
    # Pergunta 1: tem crachá? Se não, vai para o login.
    if not session.get('usuario_id'):
        return redirect(url_for('adm.login_painel_pagina'))

    # Pergunta 2: o crachá é de dono? Se não, acesso proibido.
    if not usuario_eh_dono():
        abort(403)

    fuso_brasilia = pytz.timezone('America/Sao_Paulo')
    hoje = datetime.now(fuso_brasilia).date()
    data_atual = datetime.now(fuso_brasilia).strftime('%d/%m/%Y')

    agendamentos = '''
    SELECT id, nome_cliente, whatsapp, corte_nome, tempo_corte, corte_preco, barbeiro, data_hora, status
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    ORDER BY data_hora
    '''
    resultado = db.obter_dados(agendamentos, (hoje,))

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
    WHERE DATE(data_hora) = %s AND status = 'concluido'
    '''
    busca_total_concluidos = db.obter_dados(agendamentos_concluidos, (hoje,))
    total_concluidos = busca_total_concluidos[0]['total']

    agendamentos_cancelados = '''
    SELECT COUNT(*) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s AND status = 'cancelado'
    '''
    busca_agendamentos_cancelados = db.obter_dados(
        agendamentos_cancelados, (hoje,))
    total_cancelados = busca_agendamentos_cancelados[0]['total']

    faturamento_previsto = '''
    SELECT COALESCE(SUM(corte_preco), 0) AS total
    FROM agendamentos
    WHERE DATE(data_hora) = %s AND status <> 'cancelado'
    '''
    busca_faturamento_previsto = db.obter_dados(faturamento_previsto, (hoje,))
    total_previsto = busca_faturamento_previsto[0]['total']

    proximo_cliente = '''
    SELECT nome_cliente, data_hora
    FROM agendamentos
    WHERE DATE(data_hora) = %s
    AND data_hora >= %s
    AND status NOT IN ('cancelado', 'concluido', 'atendimento')
    ORDER BY data_hora
    '''
    buscar_proximos_clientes = db.obter_dados(proximo_cliente, (hoje, hoje,))

    lista_clientes = '''
    SELECT
        usuarios.nome,
        usuarios.email,
        usuarios.whatsapp,
        COUNT(agendamentos.id) AS total_agendamentos,
        COALESCE(MAX(agendamentos.data_hora), 'Sem agendamentos') AS ultima_visita
    FROM usuarios
    LEFT JOIN agendamentos
        ON usuarios.id = agendamentos.usuario_id
        AND agendamentos.status = 'concluido'
    GROUP BY
        usuarios.id,
        usuarios.nome,
        usuarios.email,
        usuarios.whatsapp
    '''
    buscar_dados_clientes = db.obter_dados(lista_clientes,)

    return render_template('painel/painel.html',
                           agendamentos=resultado,
                           total_agendamentos=total_agendamentos,
                           total_concluidos=total_concluidos,
                           total_cancelados=total_cancelados,
                           faturamento_previsto=total_previsto,
                           proximo_cliente=buscar_proximos_clientes,
                           usuarios=buscar_dados_clientes,
                           data_hoje=data_atual
                           )


@adm_routes.route('/logout-adm')
def logout():
    session.clear()
    return redirect(url_for('adm.login_painel_pagina'))


@adm_routes.route('/adm-cancelar-agendamento', methods=['POST'])
def cancelar_agendamento():

    if not session.get('usuario_id'):
        return jsonify({'erro': 'Sessão expirada. Faça login novamente.'}), 401

    if not usuario_eh_dono():
        return jsonify({'erro': 'Acesso negado.'}), 403

    try:
        dados = request.get_json(silent=True) or {}
        agendamento_id = dados.get('id')

        if not agendamento_id:
            return jsonify({'erro': 'Agendamento não informado'}), 400

        hora_agendamento = '''
        SELECT status
        FROM agendamentos
        WHERE id = %s
        '''

        resultado = db.obter_dados(hora_agendamento, (agendamento_id,))

        if not resultado:
            return jsonify({'erro': 'Agendamento não encontrado'}), 404

        status = resultado[0]['status']
        if status != 'aguardando':
            return jsonify({'erro': 'Este agendamento não pode mais ser cancelado!'}), 400

        sql_guardar_dados = '''
        UPDATE agendamentos
        SET status = 'cancelado'
        WHERE id = %s AND status = 'aguardando'
        '''
        resultado_sql = db.executar_query(sql_guardar_dados, (agendamento_id,))

        if resultado_sql:
            return jsonify({'mensagem': 'Agendamento cancelado com sucesso'}), 200

        return jsonify({'erro': 'Não foi possível cancelar o agendamento'}), 500

    except Exception as erro:
        print('Erro em /adm-cancelar-agendamento:', erro)
        return jsonify({'erro': 'Erro interno do servidor'}), 500


adm_routes.route('/adm-agendar-balcao', methods=['POST'])


def adm_agendar_balcao():
    pass
