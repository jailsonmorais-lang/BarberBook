/* ====== RECUPERAÇÃO DE SENHA ====== */
const btnEnviarCodigo = document.querySelector('a#enviarcodigo')
let emailRecupera = document.querySelector('input#whatsapp-recuperar')
const respostaRecuperaSenha = document.querySelector('div#erro-recupera-senha')
const formRecuperacao = document.querySelector('#form-recuperacao')
let codigo = document.querySelector('input#codigo')




if (btnEnviarCodigo) {
    btnEnviarCodigo.addEventListener('click', (evento) => {
        evento.preventDefault()
        if (emailRecupera.value.length == 0) {
            mostrarMensagem(respostaRecuperaSenha, 'Informe o Email!')
        } else if (!regexEmail.test(emailRecupera.value)) {
            mostrarMensagem(respostaRecuperaSenha, 'Email invalido!')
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
                            dados.mensagem || 'Se o email estiver cadastrado, enviaremos um código.'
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
                        mostrarMensagem(respostaRecuperaSenha, dados.mensagem)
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