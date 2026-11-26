# CondoHub

Sistema de Gestão de Condomínios — trabalho de RAD (IFPB).
Dupla: Gabriel Pereira de Carvalho e Felipe Oliveira Raimundo.

## Rodar localmente

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser   # no admin, defina o papel
uv run python manage.py runserver
```

## Testes

```bash
uv run python manage.py test
uv run ruff check .
```

## Estado

Rodada 0 (contratos e esqueleto) concluída. Divisão das rodadas em `docs/divisao.md`.
