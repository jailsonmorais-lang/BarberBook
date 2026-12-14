import logging
import os
import smtplib
import ssl
import textwrap
from email.message import EmailMessage
from email.utils import parseaddr

import resend

logger = logging.getLogger(__name__)


# Envia o código de recuperação usando SMTP e as credenciais configuradas no ambiente.
def _enviar_por_smtp(destinatario, codigo, remetente):
    smtp_user = os.getenv('SMTP_USER', '').strip() or parseaddr(remetente)[1]
    smtp_password = (
        os.getenv('EMAIL_SENHA') or os.getenv('SMTP_PASSWORD', '')
    ).strip().replace(' ', '')
    smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com').strip()

    try:
        smtp_port = int(os.getenv('SMTP_PORT', '465'))
    except ValueError as erro:
        raise RuntimeError('SMTP_PORT precisa ser um número válido.') from erro

    if not smtp_user:
        raise RuntimeError('Configure SMTP_USER ou um email válido em EMAIL_REMETENTE.')
    if not smtp_password:
        raise RuntimeError('Configure EMAIL_SENHA ou SMTP_PASSWORD.')

    # Monta a mensagem de texto que será enviada ao endereço do cliente.
    mensagem = EmailMessage()
    mensagem['From'] = remetente
    mensagem['To'] = destinatario
    mensagem['Subject'] = 'Recuperação de senha - Barbearia Morais'
    mensagem.set_content(textwrap.dedent(f'''\
        Olá!

        Recebemos uma solicitação de recuperação de senha para sua conta na Barbearia Morais.

        Seu código de verificação é:

        {codigo}

        Este código é válido por 10 minutos. Após esse prazo, será necessário solicitar um novo código.

        Se você não solicitou a recuperação de senha, ignore este email. Sua conta permanece segura.

        Atenciosamente,
        Equipe Barbearia Morais
    '''))

    contexto_ssl = ssl.create_default_context()
    # Usa SSL direto na porta 465 e STARTTLS nas demais portas SMTP.
    if smtp_port == 465:
        with smtplib.SMTP_SSL(
                smtp_host, smtp_port, context=contexto_ssl, timeout=20) as servidor:
            servidor.login(smtp_user, smtp_password)
            servidor.send_message(mensagem)
    else:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as servidor:
            servidor.ehlo()
            servidor.starttls(context=contexto_ssl)
            servidor.ehlo()
            servidor.login(smtp_user, smtp_password)
            servidor.send_message(mensagem)


# Envia o código de recuperação pela API HTTP do provedor Resend.
def _enviar_por_resend(destinatario, codigo, remetente):
    api_key = os.getenv('RESEND_API_KEY', '').strip()
    if not api_key:
        raise RuntimeError('RESEND_API_KEY não está configurada.')

    resend.api_key = api_key
    resposta = resend.Emails.send({
        'from': remetente,
        'to': destinatario,
        'subject': 'Recuperação de senha - Barbearia Morais',
        'text': textwrap.dedent(f'''\
            Olá!

            Recebemos uma solicitação de recuperação de senha para sua conta na Barbearia Morais.

            Seu código de verificação é:

            {codigo}

            Este código é válido por 10 minutos. Após esse prazo, será necessário solicitar um novo código.

            Se você não solicitou a recuperação de senha, ignore este email. Sua conta permanece segura.

            Atenciosamente,
            Equipe Barbearia Morais
        ''')
    })

    if not resposta or not resposta.get('id'):
        raise RuntimeError('O Resend não confirmou o envio do email.')


# Escolhe o provedor configurado e registra falhas sem ocultar o erro nos logs.
def enviar_email(destinatario, codigo):
    try:
        remetente = os.getenv('EMAIL_REMETENTE', '').strip()
        if not remetente:
            raise RuntimeError('EMAIL_REMETENTE não está configurada.')

        provedor = os.getenv('EMAIL_PROVIDER', 'smtp').strip().lower()
        # Direciona o envio ao serviço escolhido nas variáveis de ambiente.
        if provedor == 'smtp':
            _enviar_por_smtp(destinatario, codigo, remetente)
        elif provedor == 'resend':
            _enviar_por_resend(destinatario, codigo, remetente)
        else:
            raise RuntimeError('EMAIL_PROVIDER deve ser smtp ou resend.')

        return True
    except Exception:
        logger.exception('Erro ao enviar email de recuperação')
        return False
