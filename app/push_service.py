import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
from cryptography.hazmat.primitives import serialization
from pywebpush import WebPushException, webpush
from py_vapid import Vapid, VapidException
from app.models import db

logger = logging.getLogger(__name__)


# Indica que as chaves ou os dados VAPID estão ausentes ou inválidos.
class PushConfigurationError(ValueError):
    pass


# Railway: set VAPID_PUBLIC_KEY and VAPID_CLAIMS_EMAIL as documented in README.
# Set VAPID_PRIVATE_KEY to the PEM contents, not the local filename.
# Keep the pair stable; never commit or share the private key.
# Lê e valida as chaves VAPID antes de usá-las para assinar notificações push.
def obter_configuracao_vapid():
    chave_publica = os.getenv('VAPID_PUBLIC_KEY', '').strip()
    chave_privada = os.getenv('VAPID_PRIVATE_KEY', '').strip()
    email_responsavel = os.getenv('VAPID_CLAIMS_EMAIL', '').strip()

    if not chave_publica or not chave_privada or not email_responsavel:
        raise PushConfigurationError(
            'As chaves VAPID e o email do responsável precisam estar configurados.'
        )

    try:
        # Aceita a chave privada em PEM, em arquivo local ou no formato da biblioteca.
        if '-----BEGIN' in chave_privada:
            vapid = Vapid.from_pem(chave_privada.encode('utf-8'))
        else:
            caminho_chave = chave_privada
            if not os.path.isabs(caminho_chave) and not os.path.isfile(caminho_chave):
                raiz_projeto = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                caminho_chave = os.path.join(raiz_projeto, caminho_chave)

            if os.path.isfile(caminho_chave):
                vapid = Vapid.from_file(caminho_chave)
            else:
                vapid = Vapid.from_string(chave_privada)

        chave_publica_derivada = vapid.private_key.public_key().public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint
        )
        chave_publica_configurada = base64.urlsafe_b64decode(
            chave_publica + '=' * ((4 - len(chave_publica) % 4) % 4)
        )
    except (VapidException, ValueError, OSError, TypeError, binascii.Error) as erro:
        raise PushConfigurationError(
            'A chave privada VAPID está inválida ou não pode ser lida.'
        ) from erro

    # Impede o envio quando a chave pública não corresponde à chave privada.
    if (len(chave_publica_configurada) != 65
            or not hmac.compare_digest(
                chave_publica_derivada, chave_publica_configurada
            )):
        raise PushConfigurationError(
            'As chaves pública e privada VAPID não correspondem.'
        )

    return chave_publica, vapid, email_responsavel


# Produz um identificador não reversível para localizar a inscrição no banco.
def hash_endpoint(endpoint):
    return hashlib.sha256(endpoint.encode('utf-8')).hexdigest()


# Envia um aviso aos aparelhos inscritos e remove inscrições expiradas.
def enviar_notificacao_novo_agendamento():
    inscricoes = db.obter_dados(
        'SELECT endpoint, p256dh, auth FROM barber_push_subscriptions'
    )
    if not inscricoes:
        logger.info('Nenhum aparelho está inscrito para receber notificações push.')
        return

    try:
        _, chave_privada, email_responsavel = obter_configuracao_vapid()
    except PushConfigurationError as erro:
        logger.error('A configuração VAPID impede o envio de notificações: %s', erro)
        return

    mensagem = json.dumps({
        'title': 'Novo agendamento',
        'body': 'Um novo horário foi marcado. Abra o painel para conferir.',
        'url': '/painel'
    })

    # Envia individualmente para cada aparelho inscrito no serviço de push.
    for inscricao in inscricoes:
        try:
            resposta = webpush(
                subscription_info={
                    'endpoint': inscricao['endpoint'],
                    'keys': {
                        'p256dh': inscricao['p256dh'],
                        'auth': inscricao['auth']
                    }
                },
                data=mensagem,
                vapid_private_key=chave_privada,
                vapid_claims={
                    'sub': (
                        email_responsavel
                        if email_responsavel.startswith(('mailto:', 'https://'))
                        else f'mailto:{email_responsavel}'
                    )
                },
                ttl=60,
                timeout=10
            )
            logger.info(
                'Serviço de push aceitou a notificação (HTTP %s).',
                getattr(resposta, 'status_code', 'desconhecido')
            )
        except WebPushException as erro:
            resposta = getattr(erro, 'response', None)
            status = getattr(resposta, 'status_code', None)
            if status in (404, 410):
                try:
                    db.executar_query(
                        '''
                        DELETE FROM barber_push_subscriptions
                        WHERE endpoint_hash = %s
                        ''',
                        (hash_endpoint(inscricao['endpoint']),)
                    )
                except Exception:
                    logger.exception(
                        'Não foi possível remover uma inscrição push expirada.'
                    )
            else:
                logger.exception(
                    'Não foi possível enviar uma notificação push'
                )
        except Exception:
            logger.exception('Erro ao enviar uma notificação push')
