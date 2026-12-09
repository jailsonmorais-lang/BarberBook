
const modalEditarCliente = document.querySelector('#modal-editar-cliente')
const botoesEditarCliente = document.querySelectorAll('.btn-editar-cliente')
const botaoFecharModalEditar = document.querySelector('#btn-fechar-modal')
const formEditarCliente = document.querySelector('#form-editar-cliente')
const campoEditarClienteId = document.querySelector('#editar-cliente-id')
const campoEditarClienteNome = document.querySelector('#editar-cliente-nome')
const campoEditarClienteWhatsapp = document.querySelector('#editar-cliente-whatsapp')
const retornoEditarCliente = document.querySelector('#retorno-editar-cliente')
const botaoSalvarCliente = formEditarCliente
    ? formEditarCliente.querySelector('button[type="submit"]')
    : null

botoesEditarCliente.forEach(btn => {
    btn.addEventListener('click', () => {
        campoEditarClienteId.value = btn.dataset.id
        campoEditarClienteNome.value = btn.dataset.nome
        campoEditarClienteWhatsapp.value = btn.dataset.whatsapp
        modalEditarCliente.showModal()
    })
})

botaoFecharModalEditar.addEventListener('click', () => {
    modalEditarCliente.close()
})

if (formEditarCliente) {
    formEditarCliente.addEventListener('submit', (evento) => {
        evento.preventDefault()
        botaoSalvarCliente.disabled = true

        const dadosCliente = {
            id: campoEditarClienteId.value,
            nome: campoEditarClienteNome.value,
            whatsapp: campoEditarClienteWhatsapp.value
        }

        fetch('/adm-editar-cliente', {
            method: 'POST',
            headers: csrfHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify(dadosCliente)
        })
            .then(resposta => resposta.json().then(dado => ({ resposta, dado })))
            .then(({ resposta, dado }) => {
                if (!resposta.ok || dado.erro) {
                    mostrarMensagem(retornoEditarCliente, dado.erro || 'Não foi possível atualizar o cliente.')
                    botaoSalvarCliente.disabled = false
                } else {
                    mostrarMensagem(retornoEditarCliente, dado.mensagem, 'sucesso')
                    window.setTimeout(() => window.location.reload(), 1200)
                }
            })
            .catch(erro => {
                console.error('Erro:', erro)
                mostrarMensagem(retornoEditarCliente, 'Não foi possível atualizar o cliente.')
                botaoSalvarCliente.disabled = false
            })
    })
}