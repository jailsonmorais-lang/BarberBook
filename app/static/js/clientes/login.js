
const email = document.querySelector('input#email-login')
const senha = document.querySelector('input#password-login')
const respostaLogin = document.querySelector('div#erro-login')
const formLogin = document.querySelector('#form-login')
const emailErrorLogin = document.querySelector('#erro-email-login')

function mostrarRespostaLogin(texto, tipo = 'erro') {
    respostaLogin.textContent = texto
    respostaLogin.classList.toggle('mensagem-sucesso', tipo === 'sucesso')
    respostaLogin.classList.toggle('mensagem-erro', tipo !== 'sucesso')
}

function limparRespostaLogin() {
    respostaLogin.textContent = ''
    respostaLogin.classList.remove('mensagem-erro', 'mensagem-sucesso')
}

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
    formLogin.addEventListener('input', limparRespostaLogin)

    formLogin.addEventListener('submit', (evento) => {
        evento.preventDefault()
        limparRespostaLogin()
        if (!validarEmailLogin()) {
            email.focus()
            return
        } else if (senha.value.length < 8) {
            mostrarRespostaLogin('A senha deve conter pelo menos 8 caracteres.')
        } else if (!/[A-Z]/.test(senha.value)) {
            mostrarRespostaLogin('A senha deve conter pelo menos uma letra maiúscula.')
        } else if (!/[a-z]/.test(senha.value)) {
            mostrarRespostaLogin('A senha deve conter pelo menos uma letra minúscula.')
        } else if (!/\d/.test(senha.value)) {
            mostrarRespostaLogin('A senha deve conter pelo menos um caractere numérico.')
        } else if (!/[^A-Za-z0-9]/.test(senha.value)) {
            mostrarRespostaLogin('A senha deve conter pelo menos um caractere especial.')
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
                        mostrarRespostaLogin(dados.erro || 'Não foi possível fazer login.')
                    } else {
                        mostrarRespostaLogin('Login realizado com sucesso!', 'sucesso')
                        setTimeout(() => {
                            window.location = '/dashboard'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro ao fazer login:', erro)
                    mostrarRespostaLogin('Erro de conexão. Tente novamente.')
                })
        }
    })
}
