// BOTÃO DE SAIR
const btnSair = document.querySelector('.btn-sair')
if (btnSair) {
    btnSair.addEventListener('click', (evento) => {
        evento.preventDefault()
        setTimeout(() => {
            window.location = '/logout-adm'
        }, 1500)
    });
}

// ABRIR FORMULÁRIO DE NOVO AGENDAMENTO
const btnNovoAgendamento = document.querySelector('button#btn-novo-agendamento');
const formBalcao = document.querySelector('form#form-balcao')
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

// CANCELAR AGENDAMENTO
const botoesCancelar = document.querySelectorAll('.btn-cancelar')
if (botoesCancelar) {
    botoesCancelar.forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.dataset.id
            console.log('id:', id)
            if (!confirm('Cancelar este agendamento?'))return;
            btn.disabled = true

            fetch('/adm-cancelar-agendamento', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ id: id })
            })
            .then(resposta => resposta.json())
            .then(dado => {
                if (dado.erro) {
                    window.alert(dado.erro)
                    btn.disabled = false
                } else {
                    window.alert(dado.mensagem)
                    window.location.reload()
                }
            })
            .catch(erro => {
                console.error('Erro:', erro)
                window.alert('Não foi possível cancelar. Tente novamente.')
                btn.disabled = false
            })
        })
    })
}