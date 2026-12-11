self.addEventListener('push', evento => {
    let dados = {}
    if (evento.data) {
        const texto = evento.data.text()
        try {
            const recebido = JSON.parse(texto)
            dados = recebido && typeof recebido === 'object'
                ? recebido
                : { body: texto }
        } catch {
            dados = { body: texto }
        }
    }

    evento.waitUntil(self.registration.showNotification(
        dados.title || 'Novo agendamento',
        {
            body: dados.body
                || 'Um novo horário foi marcado. Abra o painel para conferir.',
            icon: '/static/assets/favicon.ico/tesoura.png',
            data: { url: dados.url || '/painel' }
        }
    ))
})

self.addEventListener('notificationclick', evento => {
    evento.notification.close()

    const url = new URL(
        evento.notification.data.url,
        self.location.origin
    ).href

    evento.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then(janelas => {
                const janelaExistente = janelas.find(
                    janela => janela.url === url
                )

                if (janelaExistente) {
                    return janelaExistente.focus()
                }

                return clients.openWindow(url)
            })
    )
})