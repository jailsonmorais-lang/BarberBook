document.addEventListener('DOMContentLoaded', function () {
    const navbar = document.querySelector('.navbar')
    if (!navbar) {
        return
    }

    let ultimaPosicaoScroll = window.scrollY;

    window.addEventListener('scroll', () => {
        const posicaoAtualScroll = window.scrollY;

        if (posicaoAtualScroll > ultimaPosicaoScroll) {
            navbar.style.transform = 'translateX(-50%) translateY(-10px)';
            navbar.style.opacity = '0.8';
        } else {
            navbar.style.transform = 'translateX(-50%) translateY(0)';
            navbar.style.opacity = '1';
        }

        ultimaPosicaoScroll = posicaoAtualScroll;
    }, { passive: true })
});