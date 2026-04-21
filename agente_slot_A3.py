"""
-----------------------------------
Prioridade 0 = MAIOR prioridade do grupo (menor valor numérico = mais prioritário).
Em caso de conflito, A3 recebe o bônus +5 e os outros agentes aprendem a ceder.
"""

from base_agente_qlearning import QLearningAgent

NOME      = "Palestrante_A3"
AGENTES   = ["Palestrante_A0", "Palestrante_A1", "Palestrante_A2",
             "Palestrante_A3", "Palestrante_A4"]
PRIORIDADES = {
    "Palestrante_A0": 1,
    "Palestrante_A1": 3,
    "Palestrante_A2": 2,
    "Palestrante_A3": 0,   # maior prioridade — mantém slot preferencial
    "Palestrante_A4": 4,
}
VIZINHOS  = [n for n in AGENTES if n != NOME]
DOMINIO   = ["09:00", "10:00", "11:00", "14:00", "15:00"]

agente = QLearningAgent(NOME, VIZINHOS, DOMINIO, PRIORIDADES)