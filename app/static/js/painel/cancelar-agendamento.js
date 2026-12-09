
const modalCancelarAgendamento = document.querySelector('#modal-cancelar-agendamento')
const botoesCancelarAgendamento = document.querySelectorAll('.btn-cancelar')
const botaoFecharModal = document.querySelector('#btn-fechar-modal-de-cancelamento')
const botaoConfirmarCancelamento = document.querySelector('.btn-confirmar-cancelamento')
let idParaCancelar = null

botoesCancelarAgendamento.forEach(btn => {
    btn.addEventListener('click', () => {
        idParaCancelar = btn.dataset.id
        modalCancelarAgendamento.showModal()
    })
})

botaoFecharModal.addEventListener('click', () => {
    modalCancelarAgendamento.close()
})

botaoConfirmarCancelamento.addEventListener('click', () => {
    botaoConfirmarCancelamento.disabled = true
    modalCancelarAgendamento.close()

    fetch('/adm-cancelar-agendamento', {
        method: 'POST',
        headers: csrfHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ id: idParaCancelar })
    })
        .then(resposta => resposta.json().then(dado => ({ resposta, dado })))
        .then(({ resposta, dado }) => {
            if (!resposta.ok || dado.erro) {
                mostrarNotificacao(dado.erro || 'Não foi possível cancelar o agendamento.')
                botaoConfirmarCancelamento.disabled = false
            } else {
                mostrarNotificacao(dado.mensagem, 'sucesso')
                window.setTimeout(() => window.location.reload(), 1200)
            }
        })
        .catch(erro => {
            console.error('Erro:', erro)
            mostrarNotificacao('Não foi possível cancelar. Tente novamente.')
            botaoConfirmarCancelamento.disabled = false
        })
})