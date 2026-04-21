"""
-----------------------------------
Prioridade 4 = MENOR prioridade do grupo. Aprende rapidamente
a evitar slots já ocupados, pois sempre perde conflitos com todos os outros.
"""

from base_agente_qlearning import QLearningAgent

NOME      = "Palestrante_A4"
AGENTES   = ["Palestrante_A0", "Palestrante_A1", "Palestrante_A2",
             "Palestrante_A3", "Palestrante_A4"]
PRIORIDADES = {
    "Palestrante_A0": 1,
    "Palestrante_A1": 3,
    "Palestrante_A2": 2,
    "Palestrante_A3": 0,
    "Palestrante_A4": 4,   # menor prioridade — cede para todos
}
VIZINHOS  = [n for n in AGENTES if n != NOME]
DOMINIO   = ["09:00", "10:00", "11:00", "14:00", "15:00"]

agente = QLearningAgent(NOME, VIZINHOS, DOMINIO, PRIORIDADES)