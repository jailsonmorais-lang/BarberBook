// Cadastro
const nomeCadastro = document.querySelector('input#nome-criar')           /* Nome para criar nova conta */
const emailCadastro = document.querySelector('input#email-cadastro')      /* Email para cadastro */
const senhaCadastro = document.querySelector('input#password-criar')      /* Senha para cadastro */
const senhaConfirmar = document.querySelector('input#password-confirmar') /* Confirmar a senha de cadastro */
const whatsapp = document.querySelector('input#whatsapp')                 /* Whatsapp para cadastro */
const respostaCadastro = document.querySelector('div#erro-cadastro')
const formCadastro = document.querySelector('#form-cadastro')

if (formCadastro) {
    formCadastro.addEventListener('submit', (evento) => {
        evento.preventDefault()
        const whatsappLimpo = whatsapp.value.replace(/\D/g, '')
        if (nomeCadastro.value.length == 0) {
            mostrarMensagem(respostaCadastro, 'Campo "Nome" não pode ficar em branco!')

        } else if (/[0-9]/.test(nomeCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Nome não pode ter números!')

        } else if (nomeCadastro.value.length < 3) {
            mostrarMensagem(respostaCadastro, 'Nome muito curto!')

        } else if (!regexNome.test(nomeCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Nome tem caracteres invalidos!')

        } else if (emailCadastro.value.length == 0) {
            mostrarMensagem(respostaCadastro, 'Campo "Email" não pode ficar em branco!')

        } else if (!regexEmail.test(emailCadastro.value)) {
            mostrarMensagem(respostaCadastro, 'Email invalido!')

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

        } else if (!/^[0-9]{11}$/.test(whatsappLimpo)) {
            mostrarMensagem(respostaCadastro, 'Número de WhatsApp invalido!')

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