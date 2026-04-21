"""
------------------------

COMO FUNCIONA O Q-LEARNING AQUI:
  - Estado  = (meu_slot_atual, slots_dos_vizinhos)  → representa a situação do mundo
  - Ação    = escolher um slot do domínio            → o que o agente pode fazer
  - Q-table = dicionário {estado: {ação: valor_q}}   → memória de aprendizado
  - Recompensa = calculada com base em conflitos, prioridade e mudanças desnecessárias

CICLO DE APRENDIZADO (por iteração):
  1. Observar estado atual
  2. Escolher ação (epsilon-greedy: explorar ou exploitar)
  3. Receber recompensa
  4. Atualizar Q-table com a fórmula de Bellman
  5. Enviar mensagem aos vizinhos com o novo slot escolhido
"""

import random
import time
from collections import deque


# ── Constantes de recompensa ──────────────────────────────────────────────────
RECOMPENSA_SLOT_UNICO     =  10   # Nenhum vizinho no mesmo slot
RECOMPENSA_CONFLITO       = -20   # Dois ou mais agentes no mesmo slot
RECOMPENSA_MUDANCA_INUTIL =  -2   # Agente mudou de slot sem necessidade
RECOMPENSA_PRIORIDADE     =   5   # Agente de maior prioridade manteve slot preferencial


class QLearningAgent:
    """
    Agente Q-Learning para escolha de slots de apresentação.

    Parâmetros
    ----------
    nome        : identificador único do agente (ex: "Palestrante_A0")
    vizinhos    : lista com os nomes dos outros agentes
    dominio     : lista de slots disponíveis (ex: ["09:00", "10:00", ...])
    prioridades : dicionário {nome_agente: valor_prioridade}
    alpha       : taxa de aprendizado — quanto as novas informações sobrescrevem as antigas
    gamma       : fator de desconto — importância das recompensas futuras
    epsilon     : probabilidade inicial de exploração (ação aleatória)
    epsilon_min : valor mínimo de epsilon (nunca para de explorar totalmente)
    epsilon_dec : taxa de decaimento do epsilon por iteração
    """

    def __init__(
        self,
        nome: str,
        vizinhos: list,
        dominio: list,
        prioridades: dict,
        alpha: float = 0.1,
        gamma: float = 0.9,
        epsilon: float = 1.0,
        epsilon_min: float = 0.05,
        epsilon_dec: float = 0.995,
    ):
        self.nome       = nome
        self.vizinhos   = vizinhos
        self.dominio    = dominio          # slots disponíveis
        self.prioridades = prioridades
        self.prioridade_propria = prioridades.get(nome, 0)

        # Hiperparâmetros Q-Learning
        self.alpha       = alpha
        self.gamma       = gamma
        self.epsilon     = epsilon
        self.epsilon_min = epsilon_min
        self.epsilon_dec = epsilon_dec

        # Estado inicial: escolhe slot aleatório
        self.slot_atual  = random.choice(dominio)
        self.slot_antigo = None            # slot da iteração anterior

        # Q-table: {estado_str: {slot: valor_q}}
        # Estado é representado como string para ser hashável
        self.q_table: dict = {}

        # Caixa de mensagens recebidas dos vizinhos (simulação assíncrona)
        # deque com limite para não acumular mensagens antigas
        self.caixa_mensagens: deque = deque(maxlen=50)

        # Slots que os vizinhos escolheram (última informação recebida)
        self.slots_vizinhos: dict = {v: None for v in vizinhos}

        # Histórico de slots para métricas
        self.historico_slots: list = []
        self.historico_recompensas: list = []

    # ── Comunicação ──────────────────────────────────────────────────────────

    def enviar_mensagem(self, destinatarios: list) -> dict:
        """
        Cria a mensagem que será enviada aos vizinhos.
        O executor é responsável por entregar às caixas corretas.
        """
        return {
            "from":          self.nome,
            "slot_escolhido": self.slot_atual,
            "prioridade":    self.prioridade_propria,
            "timestamp":     time.time(),
        }

    def receber_mensagem(self, mensagem: dict):
        """Recebe e processa uma mensagem de um vizinho."""
        remetente = mensagem["from"]
        if remetente in self.slots_vizinhos:
            self.slots_vizinhos[remetente] = mensagem["slot_escolhido"]
        self.caixa_mensagens.append(mensagem)

    # ── Estado ───────────────────────────────────────────────────────────────

    def _estado_atual(self) -> str:
        """
        Codifica o estado como string hashável.
        Estado = (meu_slot, slots_dos_vizinhos_ordenados)

        Exemplo: "10:00|(Palestrante_A1:09:00,Palestrante_A2:11:00)"
        """
        vizinhos_str = ",".join(
            f"{v}:{self.slots_vizinhos[v]}" for v in sorted(self.slots_vizinhos)
        )
        return f"{self.slot_atual}|({vizinhos_str})"

    def _inicializar_estado(self, estado: str):
        """Garante que o estado exista na Q-table com valores 0."""
        if estado not in self.q_table:
            self.q_table[estado] = {slot: 0.0 for slot in self.dominio}

    # ── Política epsilon-greedy ───────────────────────────────────────────────

    def escolher_acao(self) -> str:
        """
        Escolhe um slot usando epsilon-greedy:
          - Com probabilidade epsilon   → ação aleatória (exploração)
          - Com probabilidade 1-epsilon → melhor ação conhecida (explotação)

        À medida que epsilon decai, o agente explora menos e explota mais.
        """
        estado = self._estado_atual()
        self._inicializar_estado(estado)

        if random.random() < self.epsilon:
            # Exploração: escolhe slot aleatório
            return random.choice(self.dominio)
        else:
            # Explotação: escolhe o slot com maior valor Q
            valores = self.q_table[estado]
            return max(valores, key=valores.get)

    # ── Recompensa ────────────────────────────────────────────────────────────

    def calcular_recompensa(self, novo_slot: str) -> float:
        """
        Calcula a recompensa com base nas regras do sistema:

          +10 → slot único (nenhum vizinho no mesmo slot)
          -20 → conflito direto (algum vizinho no mesmo slot)
           -2 → mudança desnecessária (mudou sem conflito anterior)
           +5 → prioridade respeitada (maior prioridade manteve slot preferencial)
        """
        recompensa = 0.0
        slots_ocupados = [
            s for s in self.slots_vizinhos.values() if s is not None
        ]

        # Verifica conflito
        tem_conflito = novo_slot in slots_ocupados

        if tem_conflito:
            recompensa += RECOMPENSA_CONFLITO           # -20

            # Verifica prioridade: se este agente tem MAIOR prioridade
            # (valor numérico MENOR = maior prioridade) que todos os conflitantes,
            # recebe bônus por manter o slot preferencial
            conflitantes_prioridades = [
                self.prioridades.get(ag, 99)
                for ag, s in self.slots_vizinhos.items()
                if s == novo_slot
            ]
            if all(
                self.prioridade_propria < p for p in conflitantes_prioridades
            ):
                recompensa += RECOMPENSA_PRIORIDADE     # +5

        else:
            recompensa += RECOMPENSA_SLOT_UNICO         # +10

        # Penalidade por mudança desnecessária
        # (mudou de slot mas não havia conflito antes)
        if (
            self.slot_antigo is not None
            and novo_slot != self.slot_antigo
        ):
            havia_conflito_antes = (
                self.slot_antigo in slots_ocupados
            )
            if not havia_conflito_antes:
                recompensa += RECOMPENSA_MUDANCA_INUTIL # -2

        return recompensa

    # ── Atualização Q-Learning (fórmula de Bellman) ──────────────────────────

    def atualizar_q(self, estado: str, acao: str, recompensa: float, proximo_estado: str):
        """
        Atualiza o valor Q usando a equação de Bellman:

          Q(s,a) ← Q(s,a) + α × [r + γ × max Q(s',a') − Q(s,a)]
                                   └── TD target ──┘  └─ TD error ─┘

          onde:
            α (alpha) = taxa de aprendizado
            γ (gamma) = fator de desconto
            r         = recompensa imediata
        """
        self._inicializar_estado(estado)
        self._inicializar_estado(proximo_estado)

        q_atual     = self.q_table[estado][acao]
        q_futuro    = max(self.q_table[proximo_estado].values())
        td_target   = recompensa + self.gamma * q_futuro
        td_error    = td_target - q_atual

        self.q_table[estado][acao] = q_atual + self.alpha * td_error

    # ── Ciclo principal de uma iteração ──────────────────────────────────────

    def executar_iteracao(self) -> dict:
        """
        Executa uma iteração completa do ciclo de aprendizado:
          1. Captura estado atual
          2. Escolhe ação (novo slot)
          3. Aplica ação (atualiza slot_atual)
          4. Calcula recompensa
          5. Captura próximo estado
          6. Atualiza Q-table
          7. Decai epsilon
          8. Registra métricas

        Retorna um dicionário com o resultado da iteração.
        """
        estado_antes = self._estado_atual()
        self.slot_antigo = self.slot_atual

        # Passo 1-2: escolhe novo slot
        novo_slot = self.escolher_acao()

        # Passo 3: aplica a ação
        self.slot_atual = novo_slot

        # Passo 4: calcula recompensa
        recompensa = self.calcular_recompensa(novo_slot)

        # Passo 5: próximo estado (após a mudança de slot)
        proximo_estado = self._estado_atual()

        # Passo 6: atualiza Q-table
        self.atualizar_q(estado_antes, novo_slot, recompensa, proximo_estado)

        # Passo 7: decai epsilon (reduz exploração gradualmente)
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_dec)

        # Passo 8: registra métricas
        self.historico_slots.append(novo_slot)
        self.historico_recompensas.append(recompensa)

        return {
            "agente":     self.nome,
            "slot":       novo_slot,
            "recompensa": recompensa,
            "epsilon":    self.epsilon,
            "conflito":   recompensa < 0,
        }

    # ── Utilitários ──────────────────────────────────────────────────────────

    def resetar_para_novo_episodio(self):
        """Reseta o estado para um novo episódio, mantendo a Q-table acumulada."""
        self.slot_atual  = random.choice(self.dominio)
        self.slot_antigo = None
        self.slots_vizinhos = {v: None for v in self.vizinhos}
        self.caixa_mensagens.clear()

    def melhor_slot(self) -> str:
        """Retorna o slot com maior valor Q médio (baseado em toda a Q-table)."""
        totais = {slot: 0.0 for slot in self.dominio}
        contagens = {slot: 0 for slot in self.dominio}

        for valores in self.q_table.values():
            for slot, q in valores.items():
                totais[slot] += q
                contagens[slot] += 1

        medias = {
            slot: (totais[slot] / contagens[slot] if contagens[slot] > 0 else 0.0)
            for slot in self.dominio
        }
        return max(medias, key=medias.get)

    def __repr__(self) -> str:
        return (
            f"QLearningAgent({self.nome} | slot={self.slot_atual} "
            f"| epsilon={self.epsilon:.3f} | estados_q={len(self.q_table)})"
        )