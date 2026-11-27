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

// ABRIR FORMULÁRIO DE NOVO AGENDAMENTO
const btnNovoAgendamento = document.querySelector('button#btn-novo-agendamento');
const formBalcao = document.querySelector('form#form-balcao')
const retornoBalcao = document.querySelector('#retorno-balcao')
const gradeHorariosBalcao = document.querySelector('#horarios-balcao')
const mensagemHorariosBalcao = document.querySelector('#mensagem-horarios-balcao')
let horarioSelecionadoBalcao = null
let requisicaoHorariosBalcao = 0

function buscarHorariosBalcao() {
    const barbeiro = formBalcao.elements.barbeiro_id.value
    const servico = formBalcao.elements.servico_id
    const data = formBalcao.elements.data.value
    const duracao = servico.selectedOptions[0].dataset.duracao
    const requisicaoAtual = ++requisicaoHorariosBalcao

    horarioSelecionadoBalcao = null
    gradeHorariosBalcao.innerHTML = ''

    if (!barbeiro || !servico.value || !data) {
        mensagemHorariosBalcao.textContent =
            'Selecione barbeiro, serviço e data para consultar os horários.'
        return
    }

    mensagemHorariosBalcao.textContent = 'Consultando horários disponíveis...'
    const parametros = new URLSearchParams({ barbeiro, data, duracao })

    fetch(`/consulta-horarios?${parametros}`)
        .then(resposta => resposta.json().then(dado => ({ resposta, dado })))
        .then(({ resposta, dado }) => {
            if (requisicaoAtual !== requisicaoHorariosBalcao) {
                return
            }
            if (!resposta.ok || dado.erro) {
                mensagemHorariosBalcao.textContent =
                    dado.erro || 'Não foi possível consultar os horários.'
                return
            }

            mensagemHorariosBalcao.textContent = 'Escolha um horário disponível:'
            dado.horarios.forEach(horario => {
                const botaoHorario = document.createElement('button')
                botaoHorario.type = 'button'
                botaoHorario.classList.add('horario-balcao')
                botaoHorario.textContent = horario
                botaoHorario.addEventListener('click', () => {
                    gradeHorariosBalcao.querySelectorAll('button').forEach(botao => {
                        botao.classList.remove('horario-balcao-selecionado')
                    })
                    botaoHorario.classList.add('horario-balcao-selecionado')
                    horarioSelecionadoBalcao = horario
                    retornoBalcao.textContent = ''
                })
                gradeHorariosBalcao.appendChild(botaoHorario)
            })
        })
        .catch(erro => {
            if (requisicaoAtual !== requisicaoHorariosBalcao) {
                return
            }
            console.error('Erro ao consultar horários do balcão:', erro)
            mensagemHorariosBalcao.textContent =
                'Não foi possível consultar os horários. Tente novamente.'
        })
}

if (formBalcao) {
    ['barbeiro_id', 'servico_id', 'data'].forEach(nomeCampo => {
        formBalcao.elements[nomeCampo].addEventListener('change', buscarHorariosBalcao)
    })
    formBalcao.addEventListener('reset', () => {
        requisicaoHorariosBalcao += 1
        horarioSelecionadoBalcao = null
        gradeHorariosBalcao.innerHTML = ''
        mensagemHorariosBalcao.textContent =
            'Selecione barbeiro, serviço e data para consultar os horários.'
    })
}

if (btnNovoAgendamento && formBalcao) {
    btnNovoAgendamento.addEventListener('click', () => {
        formBalcao.classList.toggle('escondido')

        if (formBalcao.classList.contains('escondido')) {
            btnNovoAgendamento.textContent = 'Novo Agendamento'
        } else {
            btnNovoAgendamento.textContent = 'Fechar Formulário'
        }
    });
}

if (formBalcao) {
    formBalcao.addEventListener('submit', (evento) => {
        evento.preventDefault()
        if (!horarioSelecionadoBalcao) {
            retornoBalcao.textContent = 'Escolha um horário disponível.'
            return
        }
        const botaoAgendar = formBalcao.querySelector('button[type="submit"]')
        botaoAgendar.disabled = true

        const dadosAgendamento = {
            nome_cliente: formBalcao.elements.nome_cliente.value,
            whatsapp: formBalcao.elements.whatsapp.value,
            barbeiro_id: formBalcao.elements.barbeiro_id.value,
            servico_id: formBalcao.elements.servico_id.value,
            data: formBalcao.elements.data.value,
            horario: horarioSelecionadoBalcao,
            observacoes: formBalcao.elements.observacoes.value
        }

        fetch('/adm-agendar-balcao', {
            method: 'POST',
            headers: csrfHeaders({ 'Content-Type': 'application/json' }),
            body: JSON.stringify(dadosAgendamento)
        })
            .then(resposta => resposta.json().then(dado => ({ resposta, dado })))
            .then(({ resposta, dado }) => {
                if (!resposta.ok || dado.erro) {
                    retornoBalcao.textContent = dado.erro || 'Não foi possível agendar.'
                    botaoAgendar.disabled = false
                } else {
                    window.alert(dado.mensagem)
                    window.location.reload()
                }
            })
            .catch(erro => {
                console.error('Erro no agendamento de balcão:', erro)
                retornoBalcao.textContent = 'Erro de conexão. Tente novamente.'
                botaoAgendar.disabled = false
            })
    })
}

// CANCELAR AGENDAMENTO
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
                window.alert(dado.erro)
                botaoConfirmarCancelamento.disabled = false
            } else {
                window.alert(dado.mensagem)
                window.location.reload()
            }
        })
        .catch(erro => {
            console.error('Erro:', erro)
            window.alert('Não foi possível cancelar. Tente novamente.')
            botaoConfirmarCancelamento.disabled = false
        })
})



// ATUALIZAR DADOS CLIENTE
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
                    retornoEditarCliente.textContent = dado.erro
                    botaoSalvarCliente.disabled = false
                } else {
                    window.alert(dado.mensagem)
                    window.location.reload()
                }
            })
            .catch(erro => {
                console.error('Erro:', erro)
                retornoEditarCliente.textContent = 'Não foi possível atualizar o cliente.'
                botaoSalvarCliente.disabled = false
            })
    })
}