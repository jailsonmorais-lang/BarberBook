
const btnEnviarCodigo = document.querySelector('a#enviarcodigo')
let emailRecupera = document.querySelector('input#email-recuperar')
const respostaRecuperaSenha = document.querySelector('div#erro-recupera-senha')
const formRecuperacao = document.querySelector('#form-recuperacao')
let codigo = document.querySelector('input#codigo')
const emailErrorRecupera = document.querySelector('#erro-email-recuperar')

function validarEmailRecupera() {
    const valor = emailRecupera.value.trim()
    if (!valor) {
        emailErrorRecupera.textContent = 'Informe seu email'
        return false
    }
    if (!regexEmail.test(valor)) {
        emailErrorRecupera.textContent = 'Email inválido.'
        return false
    }
    emailErrorRecupera.textContent = ''
    return true
}

emailRecupera.addEventListener('blur', validarEmailRecupera)
emailRecupera.addEventListener('input', () => {
    if (emailErrorRecupera.textContent) {
        validarEmailRecupera()
    }
})


if (btnEnviarCodigo) {
    btnEnviarCodigo.addEventListener('click', (evento) => {
        evento.preventDefault()
        if (!validarEmailRecupera()) {
            emailRecupera.focus()
            return
        } else {
            fetch('/recuperacao-de-senha', {
                method: 'POST',
                headers: csrfHeaders({
                    'content-type': 'application/json'
                }),
                body: JSON.stringify({ email: emailRecupera.value })
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        mostrarMensagem(respostaRecuperaSenha, dados.erro)
                    } else {
                        mostrarMensagem(
                            respostaRecuperaSenha,
                            dados.mensagem || 'Se o email estiver cadastrado, enviaremos um código.',
                            'sucesso'
                        )
                    }
                })
                .catch(erro => {
                    console.log('Erro de rede: ', erro)
                    mostrarMensagem(respostaRecuperaSenha, 'Erro de conexão')
                })
        }
    })
}

if (formRecuperacao) {
    formRecuperacao.addEventListener('submit', (evento) => {
        evento.preventDefault()
        if (codigo.value.length == 0) {
            mostrarMensagem(respostaRecuperaSenha, 'Digite o código!')
        } else {

            fetch('/validar-codigo', {
                method: 'POST',
                headers: csrfHeaders({
                    'content-type': 'application/json'
                }),
                body: JSON.stringify({ codigo: codigo.value })
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        mostrarMensagem(respostaRecuperaSenha, dados.erro)
                    } else {
                        mostrarMensagem(respostaRecuperaSenha, dados.mensagem, 'sucesso')
                        setTimeout(() => {
                            window.location = '/criar-senha'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro ao validar código:', erro)
                    mostrarMensagem(respostaRecuperaSenha, 'Erro de conexão. Tente novamente.')
                })
        }
    })
}
