"""Matriz de acesso (RAD §2) — dono: dupla. Cada parte transforma as suas linhas em testes
com ContratoAcesso. url_name → papéis que recebem 200 (os demais: 403; anônimo: 302).
"""

from contas.models import Papel

S, F, M = Papel.SINDICO, Papel.FUNCIONARIO, Papel.MORADOR
TODOS = {S, F, M}

MATRIZ: dict[str, set[Papel]] = {
    # 1G
    "dashboard:inicio": TODOS,
    # 2G
    "condominio:apartamentos": {S},
    "condominio:apartamento_novo": {S},
    "condominio:moradores": {S},
    "condominio:morador_novo": {S},
    "condominio:meu_cadastro": {M},
    "comunicados:lista": TODOS,
    "comunicados:novo": {S},
    # 2F
    "ocorrencias:lista": TODOS,  # morador vê só as suas
    "ocorrencias:nova": {M},
    "manutencao:lista": {S, F},
    "manutencao:novo": {F},
    # 3G
    "reservas:areas": TODOS,
    "reservas:area_nova": {S},
    "reservas:minhas": {M},
    "reservas:nova": {M},
    "reservas:todas": {S},
    # 3F
    "visitantes:autorizacoes": TODOS,  # morador vê só as suas
    "visitantes:autorizacao_nova": {M},
    "visitantes:historico": {S, F},
}
