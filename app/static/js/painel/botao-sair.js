// BOTÃO DE SAIR
const btnSair = document.querySelector('.btn-sair')
if (btnSair) {
    btnSair.addEventListener('click', (evento) => {
        evento.preventDefault()
        btnSair.disabled = true
        fetch('/logout-adm', {
            method: 'POST',
            headers: csrfHeaders()
        })
            .then(resposta => {
                if (!resposta.ok) {
                    throw new Error('Não foi possível encerrar a sessão.')
                }
                window.location = '/login-adm'
            })
            .catch(erro => {
                console.error('Erro ao sair:', erro)
                btnSair.disabled = false
                window.alert('Não foi possível sair. Tente novamente.')
            })
    });
}







