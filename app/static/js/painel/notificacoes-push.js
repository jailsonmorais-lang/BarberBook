const botaoNotificacoesPush = document.querySelector('#botao-notificacoes-push')
const statusNotificacoesPush = document.querySelector('#status-notificacoes-push')
let registroPush = null
let inscricaoPush = null
let chavePublicaPush = null

function mostrarStatusPush(texto, tipo = 'info') {
    if (statusNotificacoesPush) {
        mostrarMensagem(statusNotificacoesPush, texto, tipo)
    }
}

function chavePublicaParaBytes(chave) {
    const padding = '='.repeat((4 - chave.length % 4) % 4)
    const base64 = (chave + padding).replace(/-/g, '+').replace(/_/g, '/')
    const bytes = window.atob(base64)
    return Uint8Array.from(bytes, caractere => caractere.charCodeAt(0))
}

async function respostaJson(url, opcoes = {}) {
    const resposta = await fetch(url, {
        credentials: 'same-origin',
        ...opcoes
    })
    const dados = await resposta.json()

    if (!resposta.ok) {
        throw new Error(dados.erro || 'Não foi possível configurar as notificações.')
    }

    return dados
}

function aguardarServiceWorkerAtivo(registro) {
    if (registro.active) {
        return Promise.resolve(registro)
    }

    const worker = registro.installing || registro.waiting
    if (!worker) {
        return Promise.reject(
            new Error('O service worker não foi ativado pelo navegador.')
        )
    }

    return new Promise((resolve, reject) => {
        function verificarEstado() {
            if (worker.state === 'activated') {
                worker.removeEventListener('statechange', verificarEstado)
                resolve(registro)
            } else if (worker.state === 'redundant') {
                worker.removeEventListener('statechange', verificarEstado)
                reject(new Error('O navegador não conseguiu ativar o service worker.'))
            }
        }

        worker.addEventListener('statechange', verificarEstado)
        verificarEstado()
    })
}

async function atualizarEstadoPush() {
    registroPush = await navigator.serviceWorker.register(
        '/static/js/painel/service-worker.js'
    )
    await aguardarServiceWorkerAtivo(registroPush)

    const configuracao = await respostaJson('/push/public-key')
    chavePublicaPush = configuracao.publicKey
    inscricaoPush = await registroPush.pushManager.getSubscription()

    if (Notification.permission === 'denied') {
        botaoNotificacoesPush.textContent = inscricaoPush
            ? 'Desativar notificações neste aparelho'
            : 'Ativar notificações'
        mostrarStatusPush(
            'As notificações estão bloqueadas pelo navegador ou pelo Android. Libere a permissão para este site e para o aplicativo do navegador nas configurações.',
            'erro'
        )
    } else if (inscricaoPush && Notification.permission === 'granted') {
        botaoNotificacoesPush.textContent = 'Desativar notificações neste aparelho'
        mostrarStatusPush('Este aparelho está inscrito para receber avisos.')
    } else {
        botaoNotificacoesPush.textContent = 'Ativar notificações'
        mostrarStatusPush('Pronto para ativar notificações neste aparelho.')
    }
}

if (botaoNotificacoesPush) {
    if (!('serviceWorker' in navigator)
            || !('PushManager' in window)
            || !('Notification' in window)) {
        botaoNotificacoesPush.disabled = true
        mostrarStatusPush(
            'Este navegador não oferece suporte a notificações push.',
            'erro'
        )
    } else {
        botaoNotificacoesPush.disabled = true
        mostrarStatusPush('Preparando as notificações neste aparelho...')

        atualizarEstadoPush().catch(erro => {
            console.error('Erro ao preparar notificações push:', erro)
            mostrarStatusPush(erro.message, 'erro')
        }).finally(() => {
            botaoNotificacoesPush.disabled = false
        })

        botaoNotificacoesPush.addEventListener('click', async () => {
            botaoNotificacoesPush.disabled = true

            try {
                if (inscricaoPush) {
                    await respostaJson('/push/unsubscribe', {
                        method: 'POST',
                        headers: csrfHeaders({
                            'Content-Type': 'application/json'
                        }),
                        body: JSON.stringify({ endpoint: inscricaoPush.endpoint })
                    })

                    await inscricaoPush.unsubscribe()
                    inscricaoPush = null
                    botaoNotificacoesPush.textContent = 'Ativar notificações'
                    mostrarStatusPush('Notificações desativadas neste aparelho.')
                    return
                }

                if (!registroPush || !chavePublicaPush) {
                    throw new Error(
                        'As notificações não foram preparadas. Confira as chaves VAPID e tente novamente.'
                    )
                }

                const permissaoSolicitada = Notification.requestPermission()
                const permissao = await permissaoSolicitada
                if (permissao !== 'granted') {
                    if (permissao === 'denied') {
                        throw new Error(
                            'O navegador bloqueou as notificações. No Android, libere as notificações do aplicativo do navegador e deste site nas configurações.'
                        )
                    }
                    throw new Error(
                        'Permita notificações no navegador para ativar os avisos.'
                    )
                }

                inscricaoPush = await registroPush.pushManager.subscribe({
                    userVisibleOnly: true,
                    applicationServerKey: chavePublicaParaBytes(chavePublicaPush)
                })

                await respostaJson('/push/subscribe', {
                    method: 'POST',
                    headers: csrfHeaders({
                        'Content-Type': 'application/json'
                    }),
                    body: JSON.stringify(inscricaoPush)
                })

                botaoNotificacoesPush.textContent =
                    'Desativar notificações neste aparelho'
                mostrarStatusPush(
                    'Notificações ativadas neste aparelho.',
                    'sucesso'
                )
            } catch (erro) {
                console.error('Erro ao configurar notificações push:', erro)
                mostrarStatusPush(erro.message, 'erro')
            } finally {
                botaoNotificacoesPush.disabled = false
            }
        })
    }
}