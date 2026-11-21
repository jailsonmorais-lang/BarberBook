const cardResumo = document.querySelectorAll('div.card-resumo')
cardResumo.forEach((cards) => {
    cards.addEventListener('click', () => {
        cards.parentElement.classList.toggle('aberto')
    })
})

document.querySelector('button.btn-voltar').addEventListener('click', (evento) => {
    evento.preventDefault()
    window.location = '/dashboard'
})
// 1. Seleciona todos os botões
const botoes = document.querySelectorAll('.btn-cancelar')
// 2. Percorre cada um
if (botoes) {
    botoes.forEach(btn => {
        btn.addEventListener('click', () => {
            // 3. Pega o data-id
            const id = btn.getAttribute('data-id')
            const card = btn.closest('.card-agendamento')
            const cancelamento = card.querySelector('.cancelamento')
            if(!confirm('Deseja cancelar esse agendamento?'))return
            btn.disabled = true

            // 4. Envia para o Flask via fetch
            fetch('/cancelar-agendamento', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: id })
            })
                .then(resposta => resposta.json())
                .then(dado => {
                    if (dado.erro) {
                        mostrarMensagem(cancelamento, dado.erro)
                    } else {
                        mostrarMensagem(cancelamento, dado.mensagem)
                        setTimeout(() => {
                            window.location.reload()
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro:', erro)
                    mostrarMensagem(cancelamento, 'Ocorreu um erro ao cancelar o agendamento.')
                    btn.disabled = false
                })
        })
    })
}