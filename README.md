# CondoHub

O CondoHub é um sistema web para administrar um condomínio residencial em um único lugar: moradores e apartamentos, ocorrências, reservas de áreas comuns, comunicados, manutenção e visitantes.

## Grupo

- Gabriel Pereira de Carvalho — [@GabriellCarvallho](https://github.com/GabriellCarvallho)
- Felipe Oliveira Raimundo — [@Felipejjjj](https://github.com/Felipejjjj)

## Rodar com Docker Compose

O Compose sobe o Django, executa as migrações automaticamente e persiste o SQLite no volume `condohub_data`:

```bash
docker compose up --build
```

O sistema fica disponível em [http://localhost:8000](http://localhost:8000). A porta publicada é `8000` e o endpoint de saúde é `/saude/`.

Para parar os serviços:

```bash
docker compose down
```

## Rodar localmente

```bash
uv sync --locked
uv run python manage.py migrate
uv run python manage.py runserver
```

As variáveis suportadas são `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS` e `DJANGO_DB_PATH`. Quando `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` é obrigatória.

## Testes e cobertura

```bash
uv run python manage.py test
uv run python manage.py test --shuffle 1
uv run coverage run manage.py test --noinput --shuffle 1
uv run coverage report
uv run pre-commit run --all-files
```

A barreira de cobertura é `fail_under = 95`; migrations, testes, `manage.py`, settings, WSGI, ASGI e ambientes virtuais ficam fora da medição conforme a especificação.

## Contas e dados de demonstração

O comando `popular_demo` é idempotente: pode ser executado novamente sem duplicar
contas, apartamentos, áreas, comunicados, ocorrências, serviços, reservas ou acessos.
Ele cria as contas, apartamentos, áreas comuns e dados necessários para a apresentação:

| Papel | Usuário | Senha |
| --- | --- | --- |
| Síndico | `sindico.demo` | `CondoHub123!` |
| Funcionário | `funcionario.demo` | `CondoHub123!` |
| Morador | `morador1.demo` | `CondoHub123!` |
| Morador | `morador2.demo` | `CondoHub123!` |

Carga prevista:

```bash
uv run python manage.py popular_demo
```

As contas de demonstração usam a senha `CondoHub123!`:

## Recusas que devem ser demonstradas

1. Cadastro de morador recusado quando o apartamento não existe; regra em `condominio`.
2. Reserva recusada quando há sobreposição na mesma área; regra em `reservas`.
3. Entrada de visitante recusada sem autorização válida; regra em `visitantes`.

Cada recusa terá teste do caminho aceito, teste do caminho recusado e demonstração na apresentação. Onde cada recusa está implementada e testada:

| Recusa | Regra | Testes |
| --- | --- | --- |
| Morador em apartamento inexistente (US1) | `condominio/servicos.py` → `cadastrar_morador` | `condominio/tests_unit/test_servicos_moradores.py`, `condominio/tests_integration/test_moradores.py` |
| Apartamento com bloco e número repetidos (US2) | `condominio/servicos.py` → `cadastrar_apartamento`, `atualizar_apartamento` e a constraint `apartamento_bloco_numero_unico` | `condominio/tests_unit/test_servicos_apartamentos.py`, `condominio/tests_integration/test_apartamentos.py`, `condominio/tests_integration/test_autorizacao.py`, `condominio/tests_integration/test_concorrencia.py` |
| Reserva sobreposta na mesma área ou com término antes do início (US5) | `reservas/servicos.py` → `reservar` (verificação e gravação na mesma transação, SQLite em modo `IMMEDIATE`) e a constraint `reserva_fim_depois_do_inicio` | `reservas/tests_unit/test_servicos_reservas.py`, `reservas/tests_integration/test_reservas.py`, `reservas/tests_integration/test_concorrencia.py` |
| Morador ou funcionário publicando comunicado (US6) | `comunicados/servicos.py` → `publicar_comunicado` | `comunicados/tests_unit/test_servicos.py`, `comunicados/tests_integration/test_telas.py` |

As histórias que ainda dependem de merge na `main` estão listadas na seção Estado.

## Pipeline

O workflow em [`.github/workflows/ci.yml`](.github/workflows/ci.yml) roda em todo `push` e `pull_request`. Ele instala o lock com `uv sync --locked`, executa o pre-commit, valida as mensagens de commit convencionais, roda os testes com `--shuffle`, exige cobertura mínima de 95% e publica `coverage.xml` como artefato.

Mensagens aceitas seguem Conventional Commits, por exemplo:

```text
feat: adiciona endpoint de saúde
ci: configura pipeline de qualidade
test: cobre falha de conexão no endpoint de saúde
```

## Proposta e apresentação

- Proposta aprovada: documento da proposta compartilhado com o professor; o link público deve ser acrescentado pela dupla quando disponível.
- Cinco histórias escolhidas para a apresentação: US03, US04, US05, US09 e US10.
- Documento de divisão e contratos: [`docs/divisao.md`](docs/divisao.md).

## Estado

| História | Situação | Parte |
| --- | --- | --- |
| US1 — cadastro de moradores | Implementada | 2G (Gabriel) |
| US2 — gestão de apartamentos | Implementada | 2G (Gabriel) |
| US3 — registro de ocorrências | Implementada | 2F (Felipe) |
| US4 — acompanhamento de ocorrências | Implementada | 2F (Felipe) |
| US5 — reserva de áreas comuns | Implementada | 3G (Gabriel) |
| US6 — publicação de comunicados | Implementada | 2G (Gabriel) |
| US7 — registro de manutenção | Implementada | 2F (Felipe) |
| US8 — acompanhamento de manutenção | Implementada | 2F (Felipe) |
| US9 — autorização de visitantes | Implementada | 3F (Felipe) |
| US10 — entrada e saída de visitantes | Implementada | 3F (Felipe) |

## Ensaios de ponta a ponta

- E5: dois moradores registram ocorrências; cada um vê apenas as próprias e o síndico altera o estado.
- E6: funcionário registra serviços; síndico filtra os concluídos e abre o detalhe.
- E7: morador autoriza visitante; funcionário registra entrada e saída; síndico consulta o histórico.
- E8: cada papel acessa o painel e vê apenas os indicadores permitidos.
