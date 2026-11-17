from flask import Blueprint, abort, render_template, request, jsonify, session, redirect, url_for
from app.models import db
import bcrypt

adm_routes = Blueprint('adm', __name__)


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
    usuario_id = session.get('usuario_id')
    print(f'Identificador de quem esta logado {usuario_id}')
    if not usuario_id:
        return redirect(url_for('adm.login_painel_pagina'))

    consulta = "SELECT tipo FROM usuarios WHERE id = %s"
    resultado = db.obter_dados(consulta, (usuario_id,))

    if resultado == [] or resultado[0]['tipo'] != 'dono':
        abort(403)
    else:
        agendamentos = [
            {
                'id': 101,
                'horario': '09:00',
                'cliente_nome': 'Carlos Eduardo',
                'cliente_telefone': '(61) 9999-1111',
                'servico_nome': 'Corte Degradê',
                'duracao': 40,
                'valor': 35.00,
                'status': 'Agendado'
            },
            {
                'id': 102,
                'horario': '09:00',
                'cliente_nome': 'Carlos Eduardo',
                'cliente_telefone': '(61) 9999-1111',
                'servico_nome': 'Corte Degradê',
                'duracao': 40,
                'valor': 35.00,
                'status': 'Cancelado'
            }]
        return render_template('painel/painel.html',
                               agendamentos=agendamentos)
@adm_routes.route('/logout-adm')
def logout():
    session.clear()
    return redirect('/login-adm')

@adm_routes.route('/adm-cancelar-agendamento')
def cancelar_agendamento():
    pass