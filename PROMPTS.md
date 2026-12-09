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

## 2026-12-08 — Gabriel Pereira de Carvalho — rodada 2G (apartamentos, moradores e comunicados)

Prompt:

> Faça toda a minha parte 2 (apartamentos, moradores e comunicados) a partir do que já está na `main`, seguindo o padrão do projeto, em vários commits convencionais que eu vou enviar aos poucos.

Resultado: aceito com ajustes — mantidos o modelo `Apartamento`, os serviços, as telas de apartamentos e o teste de concorrência que eu já tinha enviado; acrescentados o modelo `Morador`, o cadastro de morador com conta e vínculo na mesma transação, `apartamento_do_morador()` para a parte de visitantes, as telas de moradores, "Meu cadastro" e comunicados no mesmo estilo das minhas views, os indicadores do painel e os testes separados em unitários e de integração (incluindo autorização conferindo o banco). Corrigidos dois problemas achados pelos testes: bloco e número acima de 10 caracteres eram aceitos (o SQLite não respeita `max_length`) e a lista de apartamentos perdia a ordem ao contar moradores. Suíte com 235 testes passando com `--shuffle` e cobertura de 98%.

## 2026-12-08 — Gabriel Pereira de Carvalho — rodada 3G (áreas comuns e reservas)

Prompt:

> Prepare a minha parte 3 (áreas comuns e reservas) do mesmo jeito da parte 2, em commits convencionais sobre ela.

Resultado: aceito — implementados o cadastro e a gestão de áreas comuns pelo síndico e a reserva da HU05 com confirmação automática, recusa de sobreposição (intervalo semiaberto: horários encostados são permitidos), de término antes do início, de horário passado e de área desativada, além das telas de nova reserva (com os horários ocupados do dia), minhas reservas e todas as reservas. A concorrência foi testada com cinco moradores pedindo o mesmo horário ao mesmo tempo (só um confirma), em dez execuções seguidas. Os testes acharam um problema: o SQLite não compara maiúsculas acentuadas, e "SALÃO" passava como diferente de "salão"; a unicidade do nome passou a usar uma chave normalizada no Python. Suíte com 312 testes passando com `--shuffle` e cobertura de 99%.

## 2026-12-08 — Felipe Oliveira Raimundo — integração final da rodada 3F

Prompt:

> Integre a parte 2 na `main`, remova os fallbacks provisórios de `visitantes`, crie `popular_demo`, implemente os ensaios E5, E6, E7 e E8 e atualize a documentação.

Resultado: concluído — `visitantes` passou a usar `condominio.Apartamento` e `apartamento_do_morador` reais, o comando `popular_demo` ficou idempotente, os ensaios E5–E8 foram adicionados e a documentação foi atualizada.

## 2026-12-09 — Felipe Oliveira Raimundo — ajustes finais de UI

Prompt:

> Inspecione e corrija os problemas finais de interface e navegação no painel, edição de moradores, nova reserva e templates gerais, sem alterar contratos de serviço.

Resultado: concluído — corrigidos o card de moradores, o fluxo “Editar contato”, a preservação da data na nova reserva e revisadas as navegações e validações da interface.

