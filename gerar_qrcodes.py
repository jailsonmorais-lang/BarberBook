from pathlib import Path
import qrcode

# Endereço público que será usado como base para os dois QR codes.
BASE_URL = "https://barberbook-production-e0456e64.up.railway.app"

# Associa cada QR code à página que deve abrir no celular.
destinos = {
    "clientes": f"{BASE_URL}/",
    "painel": f"{BASE_URL}/login-adm",
}

# Cria a pasta de saída sem gerar erro se ela já existir.
pasta_saida = Path("qrcodes")
pasta_saida.mkdir(exist_ok=True)

# Gera e salva um arquivo PNG para cada endereço configurado.
for nome, endereco in destinos.items():
    imagem = qrcode.make(endereco)
    arquivo = pasta_saida / f"qr_{nome}.png"
    imagem.save(arquivo)
    print(f"Gerado: {arquivo}")