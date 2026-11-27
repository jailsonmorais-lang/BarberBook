// Login
const email = document.querySelector('input#email-login')                 /* Email de login */
const senha = document.querySelector('input#password-login')              /* Senha de login */
const respostaLogin = document.querySelector('div#erro-login')            /* div para mostrar reposta no momento do login */
const formLogin = document.querySelector('#form-login')

if (formLogin) {
    formLogin.addEventListener('submit', (evento) => {
        evento.preventDefault()
        if (email.value.length == 0) {
            alert('Campo de Email obrigatório')
        } else if (!regexEmail.test(email.value)) {
            mostrarMensagem(respostaLogin, 'Email invalido!')
        } else if (senha.value.length < 8) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos 8 caracteres')
        } else if (!/[A-Z]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos uma letra maiúscula');
        } else if (!/[a-z]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos uma letra minúscula');
        } else if (!/\d/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos um caracter numérico');
        } else if (!/[^A-Za-z0-9]/.test(senha.value)) {
            mostrarMensagem(respostaLogin, 'A senha deve conter pelo menos um caracter especial');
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
                        respostaLogin.textContent = dados.erro || 'Não foi possível fazer login.'
                    } else {
                        mostrarMensagem(respostaLogin, 'Login realizado com sucesso!')
                        setTimeout(() => {
                            window.location = '/dashboard'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro ao fazer login:', erro)
                    respostaLogin.textContent = 'Erro de conexão. Tente novamente.'
                })
        }
    })
}