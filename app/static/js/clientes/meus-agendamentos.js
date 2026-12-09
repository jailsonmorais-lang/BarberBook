const cardResumo = document.querySelectorAll('div.card-resumo')
cardResumo.forEach((cards) => {
    cards.addEventListener('click', () => {
        cards.parentElement.classList.toggle('aberto')
    })
})

const botaoVoltar = document.querySelector('button.btn-voltar')
if (botaoVoltar) {
botaoVoltar.addEventListener('click', (evento) => {
    evento.preventDefault()
    window.location = '/dashboard'
})
}

const botoesCancelar = document.querySelectorAll('.btn-cancelar')

botoesCancelar.forEach(botaoCancelar => {
    const card = botaoCancelar.closest('.card-agendamento')
    const dialog = card.querySelector('.modal-cancelar-agendamento')
    const botaoConfirmar = dialog.querySelector('.btn-confirmar-cancelamento')
    const botaoFechar = dialog.querySelector('.btn-recusar-cancelamento')
    const mensagem = card.querySelector('.cancelamento')

    botaoCancelar.addEventListener('click', () => {
        dialog.showModal()
    })

    botaoFechar.addEventListener('click', () => {
        dialog.close()
    })

    botaoConfirmar.addEventListener('click', async () => {
        const id = botaoCancelar.dataset.id

        botaoCancelar.disabled = true
        botaoConfirmar.disabled = true

        try {
            const resposta = await fetch('/cancelar-agendamento', {
                method: 'POST',
                headers: csrfHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify({ id })
            })

            const dado = await resposta.json()

            if (!resposta.ok || dado.erro) {
                dialog.close()
                mostrarMensagem(mensagem, dado.erro || 'Não foi possível cancelar o agendamento.')
                botaoCancelar.disabled = false
                return
            }

            dialog.close()
            mostrarMensagem(mensagem, dado.mensagem, 'sucesso')

            setTimeout(() => {
                window.location.reload()
            }, 2000)
        } catch (erro) {
            console.error('Erro ao cancelar o agendamento:', erro)
            dialog.close()
            mostrarMensagem(mensagem, 'Ocorreu um erro ao cancelar o agendamento.')
            botaoCancelar.disabled = false
        } finally {
            botaoConfirmar.disabled = false
        }
    })
})
