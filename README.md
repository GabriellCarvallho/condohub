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

## Contas de demonstração

Após a integração do comando `popular_demo`, as contas previstas são:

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

## Recusas que devem ser demonstradas

1. Cadastro de morador recusado quando o apartamento não existe; regra em `condominio`.
2. Reserva recusada quando há sobreposição na mesma área; regra em `reservas`.
3. Entrada de visitante recusada sem autorização válida; regra em `visitantes`.

Cada recusa terá teste do caminho aceito, teste do caminho recusado e demonstração na apresentação. As histórias ainda não implementadas na `main` são US1–US10; elas serão concluídas nas rodadas descritas em [`docs/divisao.md`](docs/divisao.md).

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

A branch `r1/infra` implementa a infraestrutura, a esteira de qualidade, o endpoint de saúde e os testes correspondentes. As funcionalidades de domínio das rodadas seguintes permanecem pendentes até a integração das branches responsáveis.
