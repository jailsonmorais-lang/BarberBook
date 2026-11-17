// BOTÃO DE SAIR
const btnSair = document.querySelector('.btn-sair');
if (btnSair) {
    btnSair.addEventListener('click', (evento) => {
        evento.preventDefault();
        setTimeout(() => {
            window.location = '/logout-adm';
        }, 1500)
    });
}

// ABRIR FORMULÁRIO DE NOVO AGENDAMENTO
const btnNovoAgendamento = document.querySelector('button#btn-novo-agendamento');
const formBalcao = document.querySelector('form#form-balcao');
if (btnNovoAgendamento && formBalcao) {
    btnNovoAgendamento.addEventListener('click', () => {
        formBalcao.classList.toggle('escondido');

        if (formBalcao.classList.contains('escondido')) {
            btnNovoAgendamento.textContent = 'Novo Agendamento';
        } else {
            btnNovoAgendamento.textContent = 'Fechar Formulário';
        }
    });
}

// CANCELAR AGENDAMENTO
const btnCancelarAgendamento = document.querySelectorAll('.btn-cancelar');
if (btnCancelarAgendamento.length > 0) {
    btnCancelarAgendamento.forEach(btn => {
        btn.addEventListener('click', () => {
            const id = btn.getAttribute('data-id')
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
                } else {
                    window.alert(dado.mensagem)
                    window.location.reload()
                }
            })
            .catch(erro => {
                console.error('Erro:', erro)
                alert(erro.message)
                btn.disabled = false
            })
        })
    })
}