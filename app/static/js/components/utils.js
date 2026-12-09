
const regexEmail = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/
const regexSenha = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$/;
const regexNome = /^[A-Za-zÀ-ÿ\s]+$/

function mostrarMensagem(elemento, texto, tipo = 'erro') {
    if (!elemento) return

    elemento.textContent = texto || ''
    elemento.classList.toggle('mensagem-erro', Boolean(texto) && tipo === 'erro')
    elemento.classList.toggle('mensagem-sucesso', Boolean(texto) && tipo === 'sucesso')
    elemento.classList.toggle('mensagem-info', Boolean(texto) && tipo === 'info')
}

function limparMensagem(elemento) {
    if (!elemento) return

    elemento.textContent = ''
    elemento.classList.remove('mensagem-erro', 'mensagem-sucesso', 'mensagem-info')
}

let timeoutNotificacao

function mostrarNotificacao(texto, tipo = 'erro') {
    let notificacao = document.querySelector('#notificacao-global')

    if (!notificacao) {
        notificacao = document.createElement('div')
        notificacao.id = 'notificacao-global'
        notificacao.className = 'notificacao-global'
        notificacao.setAttribute('aria-live', 'polite')
        document.body.appendChild(notificacao)
    }

    notificacao.setAttribute('role', tipo === 'erro' ? 'alert' : 'status')
    mostrarMensagem(notificacao, texto, tipo)
    notificacao.classList.add('visivel')

    window.clearTimeout(timeoutNotificacao)
    timeoutNotificacao = window.setTimeout(() => {
        notificacao.classList.remove('visivel')
    }, 5000)
}

function csrfHeaders(headers = {}) {
    const metaToken = document.querySelector('meta[name="csrf-token"]')
    return {
        ...headers,
        'X-CSRF-Token': metaToken ? metaToken.content : ''
    }
}




function configurarBotaoMostrarSenha(botaoSeletor, inputSeletor, imgSeletor) {
    const botao = document.querySelector(botaoSeletor)
    const input = document.querySelector(inputSeletor)
    const imagem = document.querySelector(imgSeletor)

    if (!botao || !input || !imagem) return;

    botao.addEventListener('click', () => {
        if (input.type === 'password') {
            input.type = 'text'
            imagem.src = '/static/assets/olho-aberto.svg'
            botao.setAttribute('aria-label', 'Ocultar senha')
            botao.setAttribute('aria-pressed', 'true')
        } else {
            input.type = 'password'
            imagem.src = '/static/assets/olho-fechado.svg'
            botao.setAttribute('aria-label', 'Mostrar senha')
            botao.setAttribute('aria-pressed', 'false')
        }
    })
}
configurarBotaoMostrarSenha('#btn-mostrar-senha-login', '#password-login', '#icone-olho-login')
configurarBotaoMostrarSenha('#btn-mostrar-senha-login', '#password-adm', '#icone-olho-login')
configurarBotaoMostrarSenha('#btn-mostrar-senha-cadastro', '#password-criar', '#icone-olho-criar')
configurarBotaoMostrarSenha('#btn-mostrar-senha-confirmar', '#password-confirmar', '#icone-olho-confirmar')
configurarBotaoMostrarSenha('#btn-mostrar-nova-senha', '#nova-senha', '#icone-olho-nova-senha')
configurarBotaoMostrarSenha('#btn-mostrar-nova-senha-confirmar', '#confirmar-nova-senha', '#icone-olho-confirmar-nova-senha')