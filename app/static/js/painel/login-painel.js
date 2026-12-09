const email = document.querySelector('input#email-login-adm')
const senha = document.querySelector('input#password-adm')
const retornoAdm = document.querySelector('div#retorno-adm')
const formLoginAdm = document.querySelector('#form-login-adm')

if (formLoginAdm) {
    formLoginAdm.addEventListener('input', () => limparMensagem(retornoAdm))

    formLoginAdm.addEventListener('submit', (evento) => {
        evento.preventDefault()
        limparMensagem(retornoAdm)
        if (email.value.trim().length === 0) {
            mostrarMensagem(retornoAdm, 'Campo de Email obrigatório')
        } else if (!regexEmail.test(email.value)) {
            mostrarMensagem(retornoAdm, 'Email inválido.')
        } else if (senha.value.length < 8) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos 8 caracteres.')
        } else if (!/[A-Z]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos uma letra maiúscula.')
        } else if (!/[a-z]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos uma letra minúscula.')
        } else if (!/\d/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos um caractere numérico.')
        } else if (!/[^A-Za-z0-9]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos um caractere especial.')
        } else {
            const dadosParaLogin = {
                email: email.value,
                senha: senha.value,
            }
            fetch('/login-painel', {
                method: 'POST',
                headers: csrfHeaders({
                    'Content-Type': 'application/json'
                }),
                body: JSON.stringify(dadosParaLogin)
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        mostrarMensagem(retornoAdm, dados.erro || 'Não foi possível fazer login.')
                    } else {
                        mostrarMensagem(retornoAdm, 'Login realizado com sucesso!', 'sucesso')
                        setTimeout(() => {
                            window.location = '/painel'
                        }, 1500)
                    }
                })
                .catch(erro => {
                    console.error('Erro:', erro)
                    mostrarMensagem(retornoAdm, 'Erro ao realizar o login.')
                })
        }
    })
}