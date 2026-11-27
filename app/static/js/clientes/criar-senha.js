/* ====== REDEFINIR SENHA ====== */
const formCriarSenha = document.querySelector('#form-criar-senha')
let novaSenha = document.querySelector('input#nova-senha')
let confirmarNovaSenha = document.querySelector('input#confirmar-nova-senha')
const respostaCriarNovaSenha = document.querySelector('div#erro-criar-nova-senha')


if (formCriarSenha) {
    formCriarSenha.addEventListener('submit', (evento) => {
        evento.preventDefault()
        if (novaSenha.value.length == 0) {
            mostrarMensagem(respostaCriarNovaSenha, 'Digite nova senha!')
        } else if (novaSenha.value.length < 8) {
            mostrarMensagem(respostaCriarNovaSenha, 'Senha deve conter no minimo 8 caracteres')
        } else if (!/[A-Z]/.test(novaSenha.value)) {
            mostrarMensagem(respostaCriarNovaSenha, 'Senha deve conter pelo menos uma letra maiúscula')
        } else if (!/[a-z]/.test(novaSenha.value) || !/\d/.test(novaSenha.value) || !/[^A-Za-z0-9]/.test(novaSenha.value) || /\s/.test(novaSenha.value)) {
            mostrarMensagem(respostaCriarNovaSenha, 'Inclua minúscula, número e símbolo; não use espaços.')
        } else if (novaSenha.value !== confirmarNovaSenha.value) {
            mostrarMensagem(respostaCriarNovaSenha, 'As senhas não coincidem!')
        } else {
            fetch('/criar-senha', {
                method: 'POST',
                headers: csrfHeaders({
                    'content-type': 'application/json'
                }),
                body: JSON.stringify({ senha: novaSenha.value })
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        mostrarMensagem(respostaCriarNovaSenha, dados.erro)
                    } else {
                        mostrarMensagem(respostaCriarNovaSenha, dados.mensagem)
                        setTimeout(() => {
                            window.location = '/'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro ao redefinir senha:', erro)
                    mostrarMensagem(respostaCriarNovaSenha, 'Erro de conexão. Tente novamente.')
                })
        }
    })
}