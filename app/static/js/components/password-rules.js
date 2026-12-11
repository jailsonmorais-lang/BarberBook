document.querySelectorAll('.regras-senha').forEach((regras) => {
    const form = regras.closest('form')
    const senha = form && form.querySelector('input[type="password"]')

    if (!form || !senha) {
        return
    }

    const botaoLogin = form.querySelector('button[type="submit"]')
    const mostrarRegras = () => regras.classList.add('regras-senha--visivel')
    const ocultarRegras = () => regras.classList.remove('regras-senha--visivel')

    form.addEventListener('focusin', (evento) => {
        if (evento.target === senha) {
            mostrarRegras()
        } else if (
            evento.target.matches('input:not([type="hidden"])')
            || evento.target === botaoLogin
        ) {
            ocultarRegras()
        }
    })

    form.addEventListener('submit', ocultarRegras)

    if (document.activeElement === senha) {
        mostrarRegras()
    }
})
