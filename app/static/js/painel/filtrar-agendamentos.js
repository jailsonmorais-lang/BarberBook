const inputData = document.getElementById('filtro-data')
const formFiltro = document.querySelector('.form-filtro-data')
if (formFiltro && inputData) {
    inputData.addEventListener('change', () => {
        formFiltro.requestSubmit()
    })
}

