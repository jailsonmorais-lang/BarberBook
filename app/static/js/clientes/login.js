
const email = document.querySelector('input#email-login')
const senha = document.querySelector('input#password-login')
const respostaLogin = document.querySelector('div#erro-login')
const formLogin = document.querySelector('#form-login')
const emailErrorLogin = document.querySelector('#erro-email-login')

function validarEmailLogin() {
    const valor = email.value.trim()
    if (!valor) {
        emailErrorLogin.textContent = 'Informe seu email'
        return false
    }

    if (!regexEmail.test(valor)) {
        emailErrorLogin.textContent = 'Email inválido.'
        return false
    }

    emailErrorLogin.textContent = ''
    return true
}

email.addEventListener('blur', validarEmailLogin)
email.addEventListener('input', () => {
    if (emailErrorLogin.textContent) {
        validarEmailLogin()
    }
})

if (formLogin) {
    formLogin.addEventListener('input', () => limparMensagem(respostaLogin))

    formLogin.addEventListener('submit', (evento) => {
        evento.preventDefault()
        limparMensagem(respostaLogin)
        if (!validarEmailLogin()) {
            email.focus()
            return
        } else if (senha.value.length < 8) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos 8 caracteres.')
        } else if (!/[A-Z]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos uma letra maiúscula.')
        } else if (!/[a-z]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos uma letra minúscula.')
        } else if (!/\d/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos um caractere numérico.')
        } else if (!/[^A-Za-z0-9]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos um caractere especial.')
        } else {
            const dadosParaLogin = {
                email: email.value,
                senha: senha.value,
            }
            fetch('/', {
                method: 'POST',
                headers: csrfHeaders({
                    'Content-Type': 'application/json'
                }),
                body: JSON.stringify(dadosParaLogin)
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        mostrarMensagem(respostaLogin, dados.erro || 'Não foi possível fazer login.')
                    } else {
                        mostrarMensagem(respostaLogin, 'Login realizado com sucesso!', 'sucesso')
                        setTimeout(() => {
                            window.location = '/dashboard'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro ao fazer login:', erro)
                    mostrarMensagem(respostaLogin, 'Erro de conexão. Tente novamente.')
                })
        }
    })
}
