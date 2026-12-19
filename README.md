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

Copie `.env.example` para `.env` (`Copy-Item .env.example .env`), substitua os valores de exemplo e mantenha
`SESSION_COOKIE_SECURE=false` somente no desenvolvimento local via HTTP. Em
produção HTTPS, configure `SESSION_COOKIE_SECURE=true`. Depois, inicie o aplicativo:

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

O projeto aceita `DB_NAME` ou `DB_DATABASE` para o nome do banco. `SECRET_KEY`
é obrigatória e deve ser única, aleatória e estável entre reinicializações.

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

Crie primeiro o banco MySQL e configure as variáveis de conexão. Para uma
instalação nova, execute `schema.sql` nesse banco. O arquivo cria as tabelas
`usuarios`, `agendamentos` e `barber_push_subscriptions`; ele não altera tabelas
existentes nem substitui um processo de migração. Faça backup e revise o esquema
antes de aplicar mudanças a uma instalação existente.

Crie a primeira conta administrativa interativamente, sem colocar a senha em
argumentos ou no código:

```powershell
python scripts\create_admin.py
```

O comando exige que o esquema exista e usa as credenciais de banco configuradas
no `.env`. Ele não transforma uma conta existente em administradora.

Para instalações já existentes, confira que `usuarios.whatsapp` aceita `NULL`
e mantém `UNIQUE`: o cadastro Google pode não fornecer esse dado.

## Backups e restauração

Backup significa uma cópia de segurança. Os nomes dos arquivos e das variáveis
abaixo foram mantidos para que comandos e configurações existentes continuem
funcionando.

Configure um arquivo de opções MySQL **fora do repositório**, com permissão de
leitura restrita ao usuário da aplicação/backup:

```ini
[client]
host=seu-host
port=3306
user=usuario_de_backup
password=sua_senha
```

No Windows, limite as permissões desse arquivo com as ACLs do sistema; não o
coloque no `.env`, no Git ou na pasta pública do site. Configure o caminho em
`MYSQL_CNF_FILE` e escolha um destino de backup protegido e criptografado. O
Dump contém dados pessoais e o script não criptografa o arquivo por conta própria.

O script requer `mysqldump` no `PATH`:

```powershell
$env:MYSQL_CNF_FILE = 'C:\caminho\seguro\mysql-client.cnf'
$env:BACKUP_DIR = 'D:\Backups\BarberBook'
python scripts\backup_mysql.py --retencao-dias 30
```

Para restaurar, `mysql` precisa estar no `PATH`. Use um banco de teste sempre que
possível: a restauração pode substituir as tabelas do banco configurado.

```powershell
python scripts\restore_mysql.py 'D:\Backups\BarberBook\barberbook_20261217T120000Z.sql.gz' --confirmar-sobrescrita
```

O comando pede que você digite `RESTAURAR` antes de importar. Agende o backup
diário pelo Agendador de Tarefas ou use os backups gerenciados pelo provedor de
hospedagem. Para produção com mais de um processo/instância, configure um
armazenamento compartilhado para o Flask-Limiter; `memory://` é local ao processo
e perde os contadores quando ele reinicia.

Defina retenção, acesso e criptografia dos backups conforme a operação. Faça
restaurações de teste regularmente e registre o tempo necessário para voltar ao ar.

## Aviso de privacidade

O endpoint `/privacidade` mostra o modelo inicial em
`app/templates/clientes/privacidade.html`. Configure `PRIVACY_CONTROLLER_NAME`,
`PRIVACY_CONTACT_EMAIL` e `PRIVACY_EFFECTIVE_DATE` no ambiente antes de publicar.
Revise o texto para refletir o responsável real, as finalidades e bases legais,
fornecedores, retenção de dados e canal de solicitações. O texto incluído é um
ponto de partida, não uma revisão jurídica.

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

Execute os testes automatizados:

```powershell
python -m unittest discover -s tests -v
```

Os testes de rotas usam um banco simulado; eles não substituem o teste de
integração com MySQL e serviços externos. Antes de cada publicação, valide em
um ambiente de homologação: cadastro/login, recuperação de senha, Google OAuth,
agendamento e conflitos de horário, cancelamento, agendamento de balcão,
financeiro, notificações push, backup e restauração.

## Autor

**Jailson Morais** — [GitHub](https://github.com/jailsonmorais-lang)

## Licença

Este projeto está sob a licença MIT. Consulte [LICENSE](LICENSE).
