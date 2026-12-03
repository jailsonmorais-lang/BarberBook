// Cadastro
const nomeCadastro = document.querySelector('input#nome-criar')           /* Nome para criar nova conta */
const emailCadastro = document.querySelector('input#email-cadastro')      /* Email para cadastro */
const senhaCadastro = document.querySelector('input#password-criar')      /* Senha para cadastro */
const senhaConfirmar = document.querySelector('input#password-confirmar') /* Confirmar a senha de cadastro */
const whatsapp = document.querySelector('input#whatsapp')                 /* Whatsapp para cadastro */
const respostaCadastro = document.querySelector('div#erro-cadastro')
const formCadastro = document.querySelector('#form-cadastro')
const emailError = document.querySelector('#email-error')
const nomeError = document.querySelector('#nome-error')
const whatsappError = document.querySelector('#whatsapp-error')

function validarNome() {
    const valor = nomeCadastro.value.trim()
    if (!valor) {
        nomeError.textContent = 'Informe seu nome'
        return false
    }

    if (!regexNome.test(valor)) {
        nomeError.textContent = 'Nome inválido.'
        return false
    }
    nomeError.textContent = ''
    return true
}

nomeCadastro.addEventListener('blur', validarNome)
nomeCadastro.addEventListener('input', () => {
    if (nomeError.textContent) {
        validarNome()
    }
})

function validarEmail() {
    const valor = emailCadastro.value.trim()
    if (!valor) {
        emailError.textContent = 'Informe seu email'
        return false
    }

    if (!regexEmail.test(valor)) {
        emailError.textContent = 'Email inválido.'
        return false
    }

    emailError.textContent = ''
    return true
}

function validarWhatsapp() {
    const valor = whatsapp.value.replace(/\D/g, '')
    if (!valor) {
        whatsappError.textContent = 'Informe seu número de WhatsApp.'
        return false
    }

    if (!/^\d{11}$/.test(valor)) {
        whatsappError.textContent = 'Informe um WhatsApp com DDD e 11 dígitos.'
        return false
    }

    whatsappError.textContent = ''
    return true
}

emailCadastro.addEventListener('blur', validarEmail)
emailCadastro.addEventListener('input', () => {
    if (emailError.textContent) {
        validarEmail()
    }
})
whatsapp.addEventListener('blur', validarWhatsapp)
whatsapp.addEventListener('input', () => {
    const somenteNumeros = whatsapp.value.replace(/\D/g, '')

    if (whatsapp.value !== somenteNumeros) {
        whatsapp.value = somenteNumeros
    }

    if (whatsappError.textContent) {
        validarWhatsapp()
    }
})

if (formCadastro) {
    formCadastro.addEventListener('submit', (evento) => {
        evento.preventDefault()
        const whatsappLimpo = whatsapp.value.replace(/\D/g, '')
        if (!validarNome()) {
            nomeCadastro.focus()
            return

        } else if (!validarEmail()) {
            emailCadastro.focus()
            return

        } else if (!validarWhatsapp()) {
            whatsapp.focus()
            return

        } else if (senhaCadastro.value.length < 8) {
            mostrarMensagem(respostaCadastro, 'Senha deve conter no minimo 8 caracteres!')

        } else if (!/[A-Z]/.test(senhaCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Senha deve conter pelo menos uma letra maiúscula!')

        } else if (!/[a-z]/.test(senhaCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Senha deve conter pelo menos uma letra minúscula!')
        } else if (!/[0-9]/.test(senhaCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Senha deve conter pelo menos um número!')

        } else if (!/[!@#$%^&*(),.?":{}|<>_]/.test(senhaCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Senha deve conter pelo menos um caractere especial!')

        } else if (/\s/.test(senhaCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Senha não pode conter espaços!')

        } else if (senhaConfirmar.value !== senhaCadastro.value) {
            mostrarMensagem(respostaCadastro, 'As senhas não coincidem!')

        } else {

            const dadosCadastro = {
                nome: nomeCadastro.value,
                email: emailCadastro.value,
                senha: senhaCadastro.value,
                whatsapp: whatsappLimpo
            }

            fetch('/cadastro', {
                method: 'POST',
                headers: csrfHeaders({ 'Content-Type': 'application/json' }),
                body: JSON.stringify(dadosCadastro)
            })
                .then(resposta => resposta.json().then(dados => ({ resposta, dados })))
                .then(({ resposta, dados }) => {
                    if (!resposta.ok || dados.erro) {
                        respostaCadastro.textContent = dados.erro || 'Não foi possível cadastrar.'
                    } else {
                        respostaCadastro.textContent = dados.mensagem
                        setTimeout(() => {
                            window.location = '/'
                        }, 2000)
                    }
                })
                .catch(erro => {
                    console.error('Erro:', erro)
                    respostaCadastro.textContent = 'Ocorreu um erro ao cadastrar. Tente novamente mais tarde.'
                })
        }
    })
}