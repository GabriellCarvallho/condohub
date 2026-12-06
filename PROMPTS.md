# Registro de prompts

## 2026-12-05 — Felipe Oliveira Raimundo — infraestrutura base, testes e esteira de qualidade

Prompt:

> Atue no repositório `Desktop/condohub` na branch `r1/infra` e implemente toda a parte 1F, incluindo Docker, settings por ambiente, endpoint de saúde, pre-commit, CI, cobertura, testes, README e PROMPTS.md.

Resultado: aceito com ajustes — revisada a separação entre testes unitários e de integração, atualizadas as revisões dos hooks no `.pre-commit-config.yaml` via `pre-commit autoupdate`, conferida a regra de `fail_under = 95` no `pyproject.toml` e validada a execução limpa da suíte com `--shuffle`.
