from datetime import datetime, timedelta
from app.models import db

# Define a descrição, a duração em minutos e o preço de cada serviço oferecido.
SERVICOS = {
    'Corte Clássico': ('Corte tradicional com máquina e tesoura', 45, 35),
    'Barba & Bigode': ('Alinhamento completo com navalha', 30, 25),
    'Corte + Barba': ('Combo completo para o visual perfeito', 60, 55),
    'Infantil': ('Corte especial para crianças', 35, 25),
    'Sobrancelha': ('Design e alinhamento preciso', 15, 15),
    'Platinado': ('Descoloração completa profissional', 90, 80),
}
# Relaciona os identificadores usados pelo sistema aos nomes exibidos dos barbeiros.
BARBEIROS = {'joao': 'João', 'pedro': 'Pedro', 'carlos': 'Carlos'}

# Configura os horários de abertura, fechamento e intervalo para cada dia da semana.
config_dias = {
    0: ("08:00", "18:00", 30),
    1: ("08:00", "18:00", 30),
    2: ("08:00", "18:00", 30),
    3: ("08:00", "18:00", 30),
    4: ("08:00", "18:00", 30),
    5: ("09:00", "12:00", 30),
    6: None
}


# Gera os horários possíveis de um dia conforme o expediente e o intervalo configurados.
def gerar_grade_horarios(data_alvo):
    dia_semana = data_alvo.weekday()
    regra = config_dias.get(dia_semana)

    if not regra:
        return []
    str_inicio, str_fim, min_intervalo = regra

    atual = datetime.strptime(str_inicio, '%H:%M')
    fim = datetime.strptime(str_fim, '%H:%M')
    intervalo = timedelta(minutes=min_intervalo)

    grade = []
    while atual <= fim:
        grade.append(atual.strftime('%H:%M'))
        atual += intervalo

    return grade


# Busca os agendamentos ativos de um barbeiro na data informada.
def buscar_horarios_ocupados(barbeiro, data):
    consultar = "SELECT data_hora, tempo_corte FROM agendamentos WHERE barbeiro = %s AND DATE(data_hora) = %s AND status <> 'cancelado'"
    resultado = db.obter_dados(consultar, (barbeiro, data,))
    return resultado


# Remove da grade os horários que se sobrepõem a agendamentos já existentes.
def horarios_livres(barbeiro, data, duracao):
    duracao = int(duracao)
    if duracao <= 0:
        raise ValueError('A duração precisa ser maior que zero.')

    todos = gerar_grade_horarios(data)
    regra = config_dias.get(data.weekday())
    if not regra:
        return []

    data_consulta = data.date() if isinstance(data, datetime) else data
    ocupados = buscar_horarios_ocupados(barbeiro, data_consulta)

    livres = todos.copy()

    # Compara o intervalo de cada serviço existente com cada horário oferecido.
    for agendamento in ocupados:
        inicio_existente = agendamento['data_hora']

        h, m, s = str(agendamento['tempo_corte']).split(':')
        duracao_existente = timedelta(hours=int(h), minutes=int(m))
        fim_existente = inicio_existente + duracao_existente

        for horario in todos:

            novo_horario = datetime.strptime(horario, '%H:%M').replace(
                year=data.year, month=data.month, day=data.day)
            fim_novo = novo_horario + timedelta(minutes=int(duracao))
            if novo_horario < fim_existente and fim_novo > inicio_existente:
                if horario in livres:
                    livres.remove(horario)
    return livres
