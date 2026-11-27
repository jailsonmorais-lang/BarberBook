import resend
import os
import logging

logger = logging.getLogger(__name__)


def enviar_email(destinatario, codigo):
    try:
        if not os.getenv('RESEND_API_KEY'):
            raise RuntimeError('RESEND_API_KEY não está configurada.')
        resend.api_key = os.getenv('RESEND_API_KEY')

        resend.Emails.send({
            'from': 'onboarding@resend.dev',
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
        return True

    except Exception as erro:
        logger.exception('Erro ao enviar email de recuperação')
        return False
