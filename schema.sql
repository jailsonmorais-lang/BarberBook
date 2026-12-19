-- Execute no banco de dados previamente criado para o BarberBook.
-- O script pode ser executado novamente sem recriar tabelas já existentes.

-- Guarda os dados de acesso dos clientes e do dono.
CREATE TABLE IF NOT EXISTS usuarios (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome VARCHAR(150) NOT NULL,
    email VARCHAR(100) NOT NULL,
    senha VARCHAR(255) NOT NULL,
    whatsapp VARCHAR(11) NULL,
    tipo VARCHAR(20) NOT NULL DEFAULT 'cliente',
    codigo_recuperacao CHAR(64) NULL,
    codigo_expiracao DATETIME NULL,
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_usuarios_email (email),
    UNIQUE KEY uq_usuarios_whatsapp (whatsapp),
    KEY idx_usuarios_tipo_nome (tipo, nome)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Guarda os horários, serviços e valores dos atendimentos.
CREATE TABLE IF NOT EXISTS agendamentos (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    usuario_id INT UNSIGNED NULL,
    nome_cliente VARCHAR(150) NOT NULL,
    whatsapp VARCHAR(11) NOT NULL,
    corte_nome VARCHAR(100) NOT NULL,
    corte_descricao VARCHAR(255) NOT NULL,
    tempo_corte TIME NOT NULL,
    corte_preco DECIMAL(10, 2) NOT NULL,
    barbeiro VARCHAR(100) NOT NULL,
    data_hora DATETIME NOT NULL,
    observacao VARCHAR(500) NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'aguardando',
    data_criacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_agendamentos_usuario_data (usuario_id, data_hora),
    KEY idx_agendamentos_barbeiro_data_status (barbeiro, data_hora, status),
    CONSTRAINT fk_agendamentos_usuario
        FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Guarda os aparelhos cadastrados para receber notificações.
CREATE TABLE IF NOT EXISTS barber_push_subscriptions (
    endpoint_hash CHAR(64) NOT NULL,
    endpoint TEXT NOT NULL,
    p256dh VARCHAR(255) NOT NULL,
    auth VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (endpoint_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
