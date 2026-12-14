import base64
import os
import tempfile
import unittest
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from py_vapid import Vapid

from app.push_service import PushConfigurationError, obter_configuracao_vapid


# Agrupa os testes de leitura, validação e consistência das chaves VAPID.
class VapidConfigurationTests(unittest.TestCase):
    # Cria chaves temporárias e prepara as variáveis de ambiente para cada teste.
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.private_key_path = os.path.join(self.temp_dir.name, 'private.pem')
        self.vapid = Vapid()
        self.vapid.generate_keys()
        self.vapid.save_key(self.private_key_path)
        public_key = self.vapid.private_key.public_key().public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint
        )
        self.public_key = base64.urlsafe_b64encode(public_key).decode('ascii').rstrip('=')
        self.environment = patch.dict(os.environ, {
            'VAPID_PUBLIC_KEY': self.public_key,
            'VAPID_PRIVATE_KEY': self.private_key_path,
            'VAPID_CLAIMS_EMAIL': 'barbeiro@example.com'
        })
        self.environment.start()

    # Restaura o ambiente original e apaga os arquivos temporários do teste.
    def tearDown(self):
        self.environment.stop()
        self.temp_dir.cleanup()

    # Confirma que um par correspondente de chaves é aceito.
    def test_accepts_matching_public_and_private_keys(self):
        public_key, private_key, email = obter_configuracao_vapid()

        self.assertEqual(public_key, self.public_key)
        self.assertIsInstance(private_key, Vapid)
        self.assertEqual(email, 'barbeiro@example.com')

    # Confirma que a chave privada também pode ser fornecida diretamente em PEM.
    def test_accepts_private_key_pem_from_environment(self):
        private_key_pem = self.vapid.private_pem().decode('ascii')

        with patch.dict(os.environ, {'VAPID_PRIVATE_KEY': private_key_pem}):
            _, private_key, _ = obter_configuracao_vapid()

        self.assertIsInstance(private_key, Vapid)

    # Garante que a configuração rejeita chaves pública e privada incompatíveis.
    def test_rejects_mismatched_public_and_private_keys(self):
        other_vapid = Vapid()
        other_vapid.generate_keys()
        other_public_key = other_vapid.private_key.public_key().public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint
        )
        wrong_public_key = base64.urlsafe_b64encode(
            other_public_key
        ).decode('ascii').rstrip('=')

        with patch.dict(os.environ, {'VAPID_PUBLIC_KEY': wrong_public_key}):
            with self.assertRaisesRegex(
                    PushConfigurationError, 'não correspondem'):
                obter_configuracao_vapid()

    # Garante que um arquivo ausente gera erro sem criar arquivos por engano.
    def test_rejects_missing_private_key_file_without_creating_it(self):
        missing_path = os.path.join(self.temp_dir.name, 'missing.pem')

        with patch.dict(os.environ, {'VAPID_PRIVATE_KEY': missing_path}):
            with self.assertRaises(PushConfigurationError):
                obter_configuracao_vapid()

        self.assertFalse(os.path.exists(missing_path))


# Permite executar os testes diretamente com o interpretador Python.
if __name__ == '__main__':
    unittest.main()
