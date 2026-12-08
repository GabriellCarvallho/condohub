# Registro de prompts

## 2026-12-05 — Felipe Oliveira Raimundo — infraestrutura base, testes e esteira de qualidade

Prompt:

> Atue no repositório `Desktop/condohub` na branch `r1/infra` e implemente toda a parte 1F, incluindo Docker, settings por ambiente, endpoint de saúde, pre-commit, CI, cobertura, testes, README e PROMPTS.md.

Resultado: aceito com ajustes — revisada a separação entre testes unitários e de integração, atualizadas as revisões dos hooks no `.pre-commit-config.yaml` via `pre-commit autoupdate`, conferida a regra de `fail_under = 95` no `pyproject.toml` e validada a execução limpa da suíte com `--shuffle`.

## 2026-12-07 — Felipe Oliveira Raimundo — rodada 2F (ocorrências e manutenção)

Prompt:

> Leia a especificação da Rodada 2 e implemente exclusivamente os apps `ocorrencias/` e `manutencao/`, com serviços, regras, views, templates, provedores, testes e concorrência compare-and-set.

Resultado: aceito — implementados os apps `ocorrencias/` (HU03, HU04, HU04.5 com compare-and-set) e `manutencao/` (HU07, HU08), provedores no painel e itens de menu, validados com 108 testes passando (`--shuffle`) e 97% de cobertura.
## 2026-12-08 — Felipe Oliveira Raimundo — rodada 3F (visitantes)

Prompt:

> Leia a especificação da Rodada 3 e implemente exclusivamente o app `visitantes`, com autorizações, entradas, saídas, histórico, concorrência, provedores, menu e testes.

Resultado: concluído — implementada a parte 3F na branch `r3/visitantes`, com 139 testes passando, 96% de cobertura e 20 execuções consecutivas do módulo de concorrência aprovadas.
