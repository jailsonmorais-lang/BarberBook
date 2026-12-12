# BarberBook

Sistema web de agendamento e administração para barbearias, desenvolvido com Flask, Python e MySQL.

## Funcionalidades

- Cadastro, login com senha protegida por bcrypt e login com Google.
- Recuperação de senha por código enviado por e-mail. O código expira após 10 minutos.
- Agendamento online com escolha de serviço, barbeiro, data e horário.
- Verificação de horários ocupados e de sobreposição entre serviços de durações diferentes.
- Painel administrativo para acompanhar e gerenciar agendamentos, incluindo agendamentos feitos no balcão.
- Área financeira com indicadores, evolução do faturamento e informações sobre cancelamentos.
- Proteção CSRF nas requisições que alteram dados.

### Horários de atendimento

Os horários são configurados em `app/agenda_service.py`. Atualmente, de segunda a sexta a grade vai das 08:00 às 18:00, em intervalos de 30 minutos; aos sábados, das 09:00 às 12:00; domingos não têm atendimento.

O horário de fechamento também aparece como uma opção de início. O sistema permite que o serviço termine depois do expediente; a decisão de atender nesse horário fica a critério da barbearia. Os horários que se sobrepõem a outro agendamento continuam indisponíveis.

## Tecnologias

| Área | Tecnologia |
| --- | --- |
| Aplicação web | Python, Flask e Jinja |
| Banco de dados | MySQL com `mysql-connector-python` |
| Senhas | bcrypt |
| Login Google | Flask-Dance |
| E-mail de recuperação | SMTP ou Resend |
| Proteção contra tentativas | Flask-Limiter |
| Servidor de produção | Gunicorn |

## Estrutura

```text
BarberBook/
├── main.py
├── Procfile
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── agenda_service.py
│   ├── clientes_routes.py
│   ├── painel_routes.py
│   ├── email_service.py
│   ├── models.py
│   ├── config.py
│   ├── static/
│   │   ├── assets/
│   │   ├── css/
│   │   └── js/
│   └── templates/
│       ├── clientes/
│       └── painel/
└── README.md
```

## Executar localmente

### Pré-requisitos

- Python 3.x
- MySQL em execução
- Credenciais de e-mail para testar a recuperação de senha
- Credenciais Google OAuth para testar o login com Google

### Instalação no Windows

Na raiz do projeto, crie e ative um ambiente virtual e instale as dependências:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Crie um arquivo `.env` na raiz do projeto e configure as variáveis da próxima seção. Depois, inicie o aplicativo:

```powershell
python main.py
```

A aplicação local fica disponível em `http://127.0.0.1:5000`.

## Variáveis de ambiente

Exemplo para desenvolvimento local:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=seu_usuario
DB_PASSWORD=sua_senha
DB_NAME=barbearia_db

SECRET_KEY=gere_um_valor_secreto_aleatorio

EMAIL_PROVIDER=smtp
EMAIL_REMETENTE=seu-email@gmail.com
EMAIL_SENHA=sua_senha_de_aplicativo

GOOGLE_CLIENT_ID=seu_client_id
GOOGLE_CLIENT_SECRET=seu_client_secret
```

`SECRET_KEY` é obrigatória para iniciar o aplicativo. Para gerar um valor aleatório localmente:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

O projeto aceita `DB_NAME` ou `DB_DATABASE` para o nome do banco. As tabelas e a conta administrativa não são criadas automaticamente: prepare o esquema MySQL e uma conta com o tipo de acesso de dono antes de usar o painel.

### Envio de e-mail

O padrão é SMTP (`EMAIL_PROVIDER=smtp`). Para Gmail, use uma senha de aplicativo, não a senha normal da conta. `SMTP_HOST` e `SMTP_PORT` podem ser configuradas; os padrões são `smtp.gmail.com` e `465`.

Para usar Resend, configure o provedor e um remetente autorizado no Resend:

```env
EMAIL_PROVIDER=resend
EMAIL_REMETENTE=Barbearia <nao-responda@seu-dominio-verificado.com>
RESEND_API_KEY=sua_chave_resend
```

Se o SMTP no Railway retornar `Network is unreachable`, configure essas três variáveis no serviço Railway e faça um novo deploy. O Resend envia pela API HTTPS e evita a conexão SMTP bloqueada ou indisponível. O domínio usado em `EMAIL_REMETENTE` precisa estar verificado no Resend.

Configure apenas as credenciais do provedor escolhido. Nunca inclua valores reais de senha, chaves ou segredos no Git.

### Login com Google

Configure `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` no Google Cloud. Em produção, cadastre também a URI de retorno HTTPS do domínio, terminando em `/login/google/authorized`.

## Banco de dados

O aplicativo conecta ao MySQL durante a inicialização. Ele não cria tabelas nem executa migrações automaticamente. Antes de iniciar, o banco precisa estar disponível, com o esquema esperado pelo código e com uma conta autorizada para acessar o painel.

Para permitir cadastro pelo Google sem número de WhatsApp, a coluna `usuarios.whatsapp` deve aceitar `NULL` e manter a restrição `UNIQUE` para números informados. O login grava `NULL` quando o Google não fornece esse dado; no MySQL, vários valores `NULL` são permitidos em um índice único.

## Deploy

O repositório inclui um `Procfile` com o comando de inicialização:

```text
web: python -m gunicorn main:app
```

Use uma hospedagem que suporte Python, Gunicorn e acesso ao MySQL. No ambiente de produção:

- Configure as variáveis de ambiente no painel da hospedagem, em vez de enviar o `.env`.
- Use `SESSION_COOKIE_SECURE=true` quando o site estiver servido por HTTPS.
- Não habilite `FLASK_DEBUG`.
- Configure as credenciais do banco, do e-mail e do Google OAuth para produção.
- Cadastre no Google a URI de retorno HTTPS do domínio.

As instruções específicas dependem do provedor de hospedagem escolhido.

### Notificações push no Railway

O projeto já inclui `pywebpush` em `requirements.txt`. Antes de publicar o recurso:

1. Em **Railway → serviço da aplicação → Variables**, adicione:
   - `VAPID_PUBLIC_KEY`: copie o valor atual dessa variável do `.env` local.
   - `VAPID_PRIVATE_KEY`: cole o conteúdo completo do arquivo `private_key.pem`, incluindo as linhas `BEGIN` e `END`. Não use `private_key.pem` como valor: esse arquivo local é ignorado pelo Git e não estará disponível no Railway.
   - `VAPID_CLAIMS_EMAIL`: use o mesmo email configurado no `.env` local.
2. Mantenha as chaves pública e privada correspondentes e estáveis. Não publique nem compartilhe a chave privada.
3. Confirme que o banco MySQL usado pelo Railway tem a tabela abaixo. Se ela já existir nesse banco, não precisa criá-la novamente:

```sql
CREATE TABLE IF NOT EXISTS barber_push_subscriptions (
    endpoint_hash CHAR(64) NOT NULL PRIMARY KEY,
    endpoint TEXT NOT NULL,
    p256dh VARCHAR(255) NOT NULL,
    auth VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

Depois do deploy, abra o painel pelo domínio Railway e ative as notificações em cada aparelho. Inscrições feitas no endereço do Dev Tunnel não são transferidas para o domínio Railway; cada navegador precisa autorizar o novo endereço uma vez.

## Testes

Não há uma suíte de testes automatizados configurada no repositório. Antes de publicar, teste manualmente login, recuperação de senha, login Google, agendamentos do cliente e do balcão, conflitos de horários e operações do painel usando o banco do ambiente.

## Autor

**Jailson Morais** — [GitHub](https://github.com/jailsonmorais-lang)

## Licença

Este projeto está sob a licença MIT. Consulte [LICENSE](LICENSE).
