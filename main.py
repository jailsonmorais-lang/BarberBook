import os
from app import create_app

# Cria a aplicação Flask que o servidor web importa para atender às requisições.
app = create_app()

if __name__ == '__main__':
    # Permite iniciar o servidor localmente usando a porta configurada no ambiente.
    app.run(debug=os.getenv('FLASK_DEBUG') == '1', port=int(os.getenv("PORT", default=5000)))



