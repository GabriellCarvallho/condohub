# Registro de prompts

## 2026-12-05 — Felipe Oliveira Raimundo — infraestrutura base, testes e esteira de qualidade

Prompt:

> Atue no repositório `Desktop/condohub` na branch `r1/infra` e implemente toda a parte 1F, incluindo Docker, settings por ambiente, endpoint de saúde, pre-commit, CI, cobertura, testes, README e PROMPTS.md.

Resultado: aceito com ajustes — revisada a separação entre testes unitários e de integração, atualizadas as revisões dos hooks no `.pre-commit-config.yaml` via `pre-commit autoupdate`, conferida a regra de `fail_under = 95` no `pyproject.toml` e validada a execução limpa da suíte com `--shuffle`.

## 2026-12-07 — Felipe Oliveira Raimundo — rodada 2F (ocorrências e manutenção)

Prompt:

> Leia a especificação da Rodada 2 e implemente exclusivamente os apps `ocorrencias/` e `manutencao/`, com serviços, regras, views, templates, provedores, testes e concorrência compare-and-set.

Resultado: aceito — implementados os apps `ocorrencias/` (HU03, HU04, HU04.5 com compare-and-set) e `manutencao/` (HU07, HU08), provedores no painel e itens de menu, validados com 108 testes passando (`--shuffle`) e 97% de cobertura.

## 2026-12-08 — Gabriel Pereira de Carvalho — rodada 2G (apartamentos, moradores e comunicados)

Prompt:

> Faça toda a minha parte 2 (apartamentos, moradores e comunicados) a partir do que já está na `main`, seguindo o padrão do projeto, em vários commits convencionais que eu vou enviar aos poucos.

Resultado: aceito com ajustes — mantidos o modelo `Apartamento`, os serviços, as telas de apartamentos e o teste de concorrência que eu já tinha enviado; acrescentados o modelo `Morador`, o cadastro de morador com conta e vínculo na mesma transação, `apartamento_do_morador()` para a parte de visitantes, as telas de moradores, "Meu cadastro" e comunicados no mesmo estilo das minhas views, os indicadores do painel e os testes separados em unitários e de integração (incluindo autorização conferindo o banco). Corrigidos dois problemas achados pelos testes: bloco e número acima de 10 caracteres eram aceitos (o SQLite não respeita `max_length`) e a lista de apartamentos perdia a ordem ao contar moradores. Suíte com 235 testes passando com `--shuffle` e cobertura de 98%.
