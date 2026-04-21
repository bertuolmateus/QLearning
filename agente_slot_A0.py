"""
-----------------------------------
Este arquivo define o agente A0. Ele herda TUDO da base e só precisa
declarar sua identidade: nome, lista de vizinhos, domínio e prioridades.

Prioridade 1 = segunda maior prioridade do grupo (0 é a maior).
"""

from base_agente_qlearning import QLearningAgent

NOME      = "Palestrante_A0"
AGENTES   = ["Palestrante_A0", "Palestrante_A1", "Palestrante_A2",
             "Palestrante_A3", "Palestrante_A4"]
PRIORIDADES = {
    "Palestrante_A0": 1,   # segunda maior prioridade
    "Palestrante_A1": 3,
    "Palestrante_A2": 2,
    "Palestrante_A3": 0,   # maior prioridade do grupo
    "Palestrante_A4": 4,   # menor prioridade do grupo
}
VIZINHOS  = [n for n in AGENTES if n != NOME]
DOMINIO   = ["09:00", "10:00", "11:00", "14:00", "15:00"]

agente = QLearningAgent(NOME, VIZINHOS, DOMINIO, PRIORIDADES)