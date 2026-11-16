const email = document.querySelector('input#email-login-adm')
const senha = document.querySelector('input#password-adm')
const retornoAdm = document.querySelector('div#retorno-adm')
const btnLoginAdm = document.querySelector('button#btn-login-adm')

if (btnLoginAdm) {
    btnLoginAdm.addEventListener('click', (evento) => {
        evento.preventDefault()
        if (email.value.length == 0) {
            alert('Campo de Email obrigatório')
        } else if (!regexEmail.test(email.value)) {
            mostrarMensagem(retornoAdm, 'email invalido!')
        } else if (senha.value.length < 8) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos 8 caracteres')
        } else if (!/[A-Z]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos uma letra maiúscula');
        } else if (!/[a-z]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos uma letra minúscula');
        } else if (!/\d/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos um caracter numérico');
        } else if (!/[^A-Za-z0-9]/.test(senha.value)) {
            mostrarMensagem(retornoAdm, 'A senha deve conter pelo menos um caracter especial');
        } else {
            const dadosParaLogin = {
                email: email.value,
                senha: senha.value,
            }
            fetch('/login-painel', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(dadosParaLogin)
            })
                .then(resposta => resposta.json())
                .then(dados => {
                    if (dados.erro) {
                        retornoAdm.innerHTML = dados.erro
                    } else {
                        mostrarMensagem(retornoAdm, 'Login realizado com sucesso!')
                        setTimeout(() => {
                            window.location = '/painel'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro:', erro)
                    retornoAdm.innerHTML = 'Erro ao realizar o login.'
                })
        }
    })
}