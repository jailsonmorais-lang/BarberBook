const botaoValorAnual = document.querySelector('#alternar-valor-anual')
const valorAnual = document.querySelector('#valor-anual')

if (botaoValorAnual && valorAnual) {
    const valorVisivel = valorAnual.textContent

    botaoValorAnual.addEventListener('click', () => {
        const ocultar = botaoValorAnual.getAttribute('aria-pressed') !== 'true'
        valorAnual.textContent = ocultar ? '••••••' : valorVisivel
        botaoValorAnual.setAttribute('aria-pressed', String(ocultar))
        botaoValorAnual.setAttribute(
            'aria-label',
            ocultar ? 'Mostrar faturamento anual' : 'Ocultar faturamento anual'
        )
    })
}

const svg = document.querySelector('#grafico-faturamento')
const tooltip = document.querySelector('#grafico-tooltip')
const dadosGrafico = window.dadosGraficoFinanceiro

if (svg && tooltip && dadosGrafico) {
    const namespace = 'http://www.w3.org/2000/svg'
    const largura = 960
    const altura = 330
    const margem = { superior: 20, direita: 20, inferior: 42, esquerda: 68 }
    const larguraGrafico = largura - margem.esquerda - margem.direita
    const alturaGrafico = altura - margem.superior - margem.inferior
    const valores = dadosGrafico.valores.map(Number)
    const maximo = Math.max(...valores, 1)
    const passoEixo = maximo / 4
    const formatadorMoeda = new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    })
    const criarElemento = (nome, atributos) => {
        const elemento = document.createElementNS(namespace, nome)
        Object.entries(atributos).forEach(([chave, valor]) => {
            elemento.setAttribute(chave, valor)
        })
        return elemento
    }
    const coordenadas = valores.map((valor, indice) => ({
        x: margem.esquerda + (larguraGrafico * indice / (valores.length - 1)),
        y: margem.superior + alturaGrafico - (valor / maximo * alturaGrafico),
        valor,
        mes: dadosGrafico.meses[indice]
    }))

    svg.setAttribute('viewBox', `0 0 ${largura} ${altura}`)

    const definicoes = criarElemento('defs', {})
    const gradiente = criarElemento('linearGradient', {
        id: 'grafico-gradiente',
        x1: '0',
        x2: '0',
        y1: '0',
        y2: '1'
    })
    gradiente.append(
        criarElemento('stop', {
            offset: '0%',
            'stop-color': '#6ea8df',
            'stop-opacity': '.3'
        }),
        criarElemento('stop', {
            offset: '100%',
            'stop-color': '#6ea8df',
            'stop-opacity': '0'
        })
    )
    definicoes.append(gradiente)
    svg.append(definicoes)

    for (let indice = 0; indice <= 4; indice += 1) {
        const y = margem.superior + alturaGrafico * (1 - indice / 4)
        const valor = passoEixo * indice
        const linha = criarElemento('line', {
            x1: margem.esquerda,
            x2: largura - margem.direita,
            y1: y,
            y2: y,
            class: 'grafico-grade'
        })
        const rotulo = criarElemento('text', {
            x: margem.esquerda - 12,
            y: y + 4,
            'text-anchor': 'end',
            class: 'grafico-eixo'
        })
        rotulo.textContent = formatadorMoeda.format(valor)
        svg.append(linha, rotulo)
    }

    dadosGrafico.meses.forEach((mes, indice) => {
        const rotulo = criarElemento('text', {
            x: coordenadas[indice].x,
            y: altura - 12,
            'text-anchor': 'middle',
            class: 'grafico-eixo'
        })
        rotulo.textContent = mes.slice(0, 3)
        svg.append(rotulo)
    })

    const caminho = coordenadas
        .map((ponto, indice) => `${indice === 0 ? 'M' : 'L'} ${ponto.x} ${ponto.y}`)
        .join(' ')
    const base = margem.superior + alturaGrafico
    svg.append(
        criarElemento('path', {
            d: `${caminho} L ${coordenadas[coordenadas.length - 1].x} ${base} L ${coordenadas[0].x} ${base} Z`,
            class: 'grafico-area'
        }),
        criarElemento('path', { d: caminho, class: 'grafico-linha' })
    )

    const mostrarTooltip = (ponto, evento) => {
        tooltip.textContent = `${ponto.mes}: ${formatadorMoeda.format(ponto.valor)}`
        tooltip.hidden = false
        const caixaGrafico = svg.getBoundingClientRect()
        const caixaTooltip = tooltip.getBoundingClientRect()
        const xNaTela = evento && Number.isFinite(evento.clientX)
            ? evento.clientX - caixaGrafico.left
            : ponto.x / largura * caixaGrafico.width
        const xLimitado = Math.min(
            Math.max(xNaTela, caixaTooltip.width / 2),
            caixaGrafico.width - caixaTooltip.width / 2
        )
        tooltip.style.left = `${xLimitado}px`
        tooltip.style.top = `${ponto.y / altura * caixaGrafico.height}px`
    }

    coordenadas.forEach((ponto) => {
        const circulo = criarElemento('circle', {
            cx: ponto.x,
            cy: ponto.y,
            r: 6,
            class: 'grafico-ponto',
            tabindex: '0',
            role: 'img',
            'aria-label': `${ponto.mes}: ${formatadorMoeda.format(ponto.valor)}`
        })
        circulo.addEventListener('pointerenter', (evento) => mostrarTooltip(ponto, evento))
        circulo.addEventListener('pointermove', (evento) => mostrarTooltip(ponto, evento))
        circulo.addEventListener('pointerleave', () => {
            tooltip.hidden = true
        })
        circulo.addEventListener('focus', () => mostrarTooltip(ponto))
        circulo.addEventListener('blur', () => {
            tooltip.hidden = true
        })
        svg.append(circulo)
    })
}
