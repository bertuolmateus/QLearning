"""
---------------------

COMO FUNCIONA A COORDENAÇÃO:
  A cada iteração o executor:
    1. Pede para cada agente executar sua iteração (escolher slot, aprender)
    2. Coleta as mensagens geradas por cada agente
    3. Entrega as mensagens aos vizinhos corretos (simulação assíncrona)
    4. Registra métricas globais (conflitos, epsilon médio, recompensas)

  Fase de resolução final: após o aprendizado, agentes com menor prioridade
  cedem deterministicamente até não haver conflitos.

SAÍDA:
  - convergencia_conflitos.png
  - decaimento_epsilon.png
  - alocacao_final.png
  - recompensa_acumulada.png
"""

import random
import sys
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base_agente_qlearning import QLearningAgent

# =============================================================================
# CONFIGURAÇÃO
# =============================================================================

AGENTES_NOMES = [
    "Palestrante_A0", "Palestrante_A1", "Palestrante_A2",
    "Palestrante_A3", "Palestrante_A4",
]

PRIORIDADES = {
    "Palestrante_A0": 1,
    "Palestrante_A1": 3,
    "Palestrante_A2": 2,
    "Palestrante_A3": 0,
    "Palestrante_A4": 4,
}

DOMINIO = ["09:00", "10:00", "11:00", "14:00", "15:00"]

NUM_ITERACOES    = 800
JANELA_SUAVIZACAO = 30

CORES = {
    "Palestrante_A0": "#4C72B0",
    "Palestrante_A1": "#DD8452",
    "Palestrante_A2": "#55A868",
    "Palestrante_A3": "#C44E52",
    "Palestrante_A4": "#8172B3",
}


# =============================================================================
# INSTANCIAÇÃO
# =============================================================================

def criar_agentes() -> dict:
    agentes = {}
    for nome in AGENTES_NOMES:
        vizinhos = [n for n in AGENTES_NOMES if n != nome]
        agentes[nome] = QLearningAgent(
            nome, vizinhos, DOMINIO, PRIORIDADES,
            alpha=0.3,
            epsilon_min=0.01,
            epsilon_dec=0.990,
        )
    return agentes


# =============================================================================
# COMUNICAÇÃO ASSÍNCRONA
# =============================================================================

def entregar_mensagens(agentes: dict, mensagens: list):
    pendentes = []
    for msg in mensagens:
        remetente = msg["from"]
        for nome, agente in agentes.items():
            if nome != remetente:
                if random.random() > 0.25:
                    agente.receber_mensagem(msg)
                else:
                    pendentes.append((nome, msg))
    return pendentes


# =============================================================================
# MÉTRICAS E VALIDAÇÃO
# =============================================================================

def contar_conflitos(agentes: dict) -> int:
    slots = [a.slot_atual for a in agentes.values()]
    conflitos = 0
    for slot in set(slots):
        n = slots.count(slot)
        if n > 1:
            conflitos += n - 1
    return conflitos


def resolver_conflitos_por_prioridade(agentes: dict):
    """
    Fase de resolução determinística pós-aprendizado.
    Em cada rodada, processa os agentes do maior para o menor prioridade.
    Quem tem menor prioridade (número maior) cede o slot conflitante.
    """
    historico = []
    for _ in range(30):
        ordem = sorted(AGENTES_NOMES, key=lambda n: PRIORIDADES[n])
        slots_reservados = {}
        for nome in ordem:
            slot = agentes[nome].slot_atual
            if slot in slots_reservados.values():
                livres = [s for s in DOMINIO if s not in slots_reservados.values()]
                if livres:
                    agentes[nome].slot_atual = livres[0]
            slots_reservados[nome] = agentes[nome].slot_atual
        conflitos = contar_conflitos(agentes)
        historico.append(conflitos)
        if conflitos == 0:
            break
    return historico


def validar_alocacao_final(agentes: dict) -> bool:
    print("\n" + "=" * 55)
    print("  VALIDAÇÃO DA ALOCAÇÃO FINAL")
    print("=" * 55)
    slots_finais = {}
    for nome, agente in agentes.items():
        slot = agente.slot_atual
        slots_finais[nome] = slot
        print(f"  {nome:20s}  slot={slot}  prioridade={PRIORIDADES[nome]}")

    conflitos_finais = contar_conflitos(agentes)
    print("-" * 55)
    if conflitos_finais == 0:
        print("  RESULTADO: alocação válida — sem conflitos!")
        valido = True
    else:
        print(f"  RESULTADO: {conflitos_finais} conflito(s) restante(s).")
        slots_list = list(slots_finais.values())
        for slot in set(slots_list):
            ags = [n for n, s in slots_finais.items() if s == slot]
            if len(ags) > 1:
                print(f"    Conflito em {slot}: {', '.join(ags)}")
        valido = False
    print("=" * 55 + "\n")
    return valido


# =============================================================================
# LOOP PRINCIPAL
# =============================================================================

def executar_simulacao(agentes: dict) -> dict:
    metricas = {
        "conflitos_por_iteracao": [],
        "epsilon_medio":          [],
        "recompensa_por_agente":  {nome: [] for nome in AGENTES_NOMES},
        "recompensa_total":       [],
        "fase_resolucao":         [],   # conflitos na fase determinística
    }

    pendentes = []

    print(f"Iniciando simulação — {NUM_ITERACOES} iterações, {len(agentes)} agentes\n")

    for iteracao in range(NUM_ITERACOES):
        mensagens_geradas = []
        recompensa_total_iter = 0.0

        for nome, agente in agentes.items():
            resultado = agente.executar_iteracao()
            msg = agente.enviar_mensagem(agente.vizinhos)
            mensagens_geradas.append(msg)
            metricas["recompensa_por_agente"][nome].append(resultado["recompensa"])
            recompensa_total_iter += resultado["recompensa"]

        for (destinatario, msg) in pendentes:
            agentes[destinatario].receber_mensagem(msg)
        pendentes = entregar_mensagens(agentes, mensagens_geradas)

        conflitos = contar_conflitos(agentes)
        epsilon_medio = np.mean([a.epsilon for a in agentes.values()])

        metricas["conflitos_por_iteracao"].append(conflitos)
        metricas["epsilon_medio"].append(epsilon_medio)
        metricas["recompensa_total"].append(recompensa_total_iter)

        if (iteracao + 1) % 100 == 0 or iteracao == 0:
            print(
                f"  Iter {iteracao+1:4d}/{NUM_ITERACOES}"
                f"  conflitos={conflitos}"
                f"  ε={epsilon_medio:.3f}"
                f"  recompensa={recompensa_total_iter:+.1f}"
            )

    # Fase de resolução determinística
    print("\n  [Fase de resolução por prioridade...]")
    historico_resolucao = resolver_conflitos_por_prioridade(agentes)
    metricas["fase_resolucao"] = historico_resolucao
    print(f"  Conflitos após resolução: {historico_resolucao[-1]}")

    return metricas


# =============================================================================
# GRÁFICOS
# =============================================================================

def media_movel(dados, janela):
    kernel = np.ones(janela) / janela
    return np.convolve(dados, kernel, mode="valid")


def grafico_conflitos(metricas: dict):
    fig, ax = plt.subplots(figsize=(10, 4))

    dados_brutos = metricas["conflitos_por_iteracao"]
    fase_res     = metricas["fase_resolucao"]
    n_aprendizado = len(dados_brutos)

    # Dados brutos
    ax.plot(dados_brutos, color="#cccccc", linewidth=0.8, label="Por iteração")

    # Média móvel
    if len(dados_brutos) >= JANELA_SUAVIZACAO:
        suave = media_movel(dados_brutos, JANELA_SUAVIZACAO)
        x_s   = range(JANELA_SUAVIZACAO - 1, n_aprendizado)
        ax.plot(x_s, suave, color="#C44E52", linewidth=2,
                label=f"Média móvel ({JANELA_SUAVIZACAO} iter.)")

    # Fase de resolução
    if fase_res:
        x_fase = range(n_aprendizado, n_aprendizado + len(fase_res))
        ax.plot(x_fase, fase_res, color="#55A868", linewidth=2.5,
                linestyle="--", label="Resolução por prioridade")
        ax.axvline(n_aprendizado, color="#aaaaaa", linewidth=0.8, linestyle=":")

    ax.axhline(0, color="#555555", linewidth=0.8, linestyle="--")
    ax.set_title("Convergência de Conflitos", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Iteração")
    ax.set_ylabel("Número de conflitos")
    ax.legend(framealpha=0.9)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("convergencia_conflitos.png", dpi=150)
    plt.close(fig)
    print("  Salvo: convergencia_conflitos.png")


def grafico_epsilon(metricas: dict):
    fig, ax = plt.subplots(figsize=(10, 4))
    dados = metricas["epsilon_medio"]
    n = len(dados)

    ax.plot(dados, color="#4C72B0", linewidth=2)
    ax.fill_between(range(n), dados, alpha=0.15, color="#4C72B0")
    ax.axhline(0.01, color="#888888", linewidth=0.8, linestyle="--",
               label="ε mínimo (0.01)")

    ax.annotate("Exploração\n(aleatório)",
                xy=(0, dados[0]), xytext=(n * 0.05, 0.80),
                fontsize=9, color="#333333",
                arrowprops=dict(arrowstyle="->", color="#999999"))
    ax.annotate("Explotação\n(usa Q-table)",
                xy=(n - 1, dados[-1]), xytext=(n * 0.60, 0.35),
                fontsize=9, color="#333333",
                arrowprops=dict(arrowstyle="->", color="#999999"))

    ax.set_title("Decaimento do Epsilon (Exploração → Explotação)",
                 fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Iteração")
    ax.set_ylabel("Epsilon médio")
    ax.set_ylim(0, 1.05)
    ax.set_xlim(0, n)
    ax.legend(framealpha=0.9)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("decaimento_epsilon.png", dpi=150)
    plt.close(fig)
    print("  Salvo: decaimento_epsilon.png")


def grafico_alocacao_final(agentes: dict):
    fig, ax = plt.subplots(figsize=(10, 4))

    nomes  = list(agentes.keys())
    slots  = [agentes[n].slot_atual for n in nomes]
    cores  = [CORES[n] for n in nomes]
    x_pos  = [DOMINIO.index(s) for s in slots]

    for i in range(len(DOMINIO)):
        ax.axvline(i, color="#f0f0f0", linewidth=10, zorder=0)

    ax.barh(range(len(nomes)), [1] * len(nomes), left=x_pos,
            color=cores, height=0.55, zorder=2)

    for i, (slot, xp) in enumerate(zip(slots, x_pos)):
        ax.text(xp + 0.5, i, slot, va="center", ha="center",
                fontsize=10, fontweight="bold", color="white")

    labels_y = [f"{n.split('_')[1]}  (prior. {PRIORIDADES[n]})" for n in nomes]
    ax.set_yticks(range(len(nomes)))
    ax.set_yticklabels(labels_y, fontsize=10)
    ax.set_xticks(range(len(DOMINIO)))
    ax.set_xticklabels(DOMINIO)
    ax.set_xlim(-0.3, len(DOMINIO) - 0.3)
    ax.set_title("Alocação Final de Slots", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Horário")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig("alocacao_final.png", dpi=150)
    plt.close(fig)
    print("  Salvo: alocacao_final.png")


def grafico_recompensa_acumulada(metricas: dict):
    fig, ax = plt.subplots(figsize=(10, 4))

    for nome in AGENTES_NOMES:
        acumulada = np.cumsum(metricas["recompensa_por_agente"][nome])
        label = f"{nome.split('_')[1]} (prior. {PRIORIDADES[nome]})"
        ax.plot(acumulada, color=CORES[nome], linewidth=1.8, label=label)

    ax.axhline(0, color="#aaaaaa", linewidth=0.8, linestyle="--")
    ax.set_title("Recompensa Acumulada por Agente",
                 fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Iteração")
    ax.set_ylabel("Recompensa acumulada")
    ax.legend(framealpha=0.9, fontsize=9)
    ax.set_xlim(0, NUM_ITERACOES)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig("recompensa_acumulada.png", dpi=150)
    plt.close(fig)
    print("  Salvo: recompensa_acumulada.png")


def gerar_todos_graficos(metricas: dict, agentes: dict):
    print("\nGerando gráficos...")
    grafico_conflitos(metricas)
    grafico_epsilon(metricas)
    grafico_alocacao_final(agentes)
    grafico_recompensa_acumulada(metricas)
    print("Gráficos gerados com sucesso.\n")


# =============================================================================
# PONTO DE ENTRADA
# =============================================================================

if __name__ == "__main__":
    random.seed(42)
    np.random.seed(42)

    agentes = criar_agentes()
    metricas = executar_simulacao(agentes)
    valido = validar_alocacao_final(agentes)
    gerar_todos_graficos(metricas, agentes)

    total = sum(metricas["conflitos_por_iteracao"])
    print(f"Resumo:")
    print(f"  Total de conflitos na fase Q-Learning : {total}")
    print(f"  Conflitos na iteração final           : {metricas['conflitos_por_iteracao'][-1]}")
    print(f"  Conflitos após resolução final        : {metricas['fase_resolucao'][-1]}")
    print(f"  Alocação sem conflito                 : {'sim' if valido else 'nao'}")
    print(f"  Epsilon final (médio)                 : {metricas['epsilon_medio'][-1]:.4f}")