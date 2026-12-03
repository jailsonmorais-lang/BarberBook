import resend
import os
import logging

logger = logging.getLogger(__name__)


def enviar_email(destinatario, codigo):
    try:
        api_key = os.getenv('RESEND_API_KEY', '').strip()
        if not api_key:
            raise RuntimeError('RESEND_API_KEY não está configurada.')
        resend.api_key = api_key

        remetente = (
            os.getenv('EMAIL_REMETENTE', '').strip()
            or 'onboarding@resend.dev'
        )
        resposta = resend.Emails.send({
            'from': remetente,
            'to': destinatario,
            'subject': 'Recuperação de senha - Barbearia Morais',
            'text': f'''Olá!

            Recebemos uma solicitação de recuperação de senha para sua conta na Barbearia Morais.

            Seu código de verificação é:

            🔐 {codigo}

            Este código é válido por 10 minutos. Após esse prazo, será necessário solicitar um novo código.

            Se você não solicitou a recuperação de senha, ignore este email. Sua conta permanece segura.

            Atenciosamente,
            Equipe Barbearia Morais'''

        })

        if not resposta or not resposta.get('id'):
            raise RuntimeError('O Resend não confirmou o envio do email.')

        return True

    except Exception:
        logger.exception('Erro ao enviar email de recuperação')
        return False
