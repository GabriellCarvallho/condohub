# CondoHub — Divisão da implementação

**Dupla:** Gabriel Pereira de Carvalho (G) · Felipe Oliveira Raimundo (F)
**Base:** Proposta de Projeto CondoHub (RAD/IFPB) · **Stack:** Python 3.12+, Django 5.2 LTS, SQLite, uv, Docker, GitHub Actions
**Premissas** (o template veio sem esses dados; ver Pontos em aberto, item 1): nível básico/intermediário em Django, ~50 h por pessoa, prazo ainda não informado. Por isso o cronograma está em rodadas, não em datas.

---

## 1. Como a divisão funciona

Antes de começar, a dupla faz junta a **Rodada 0**: só contratos e esqueleto, como o modelo de usuário, as exceções, as permissões, os registros do painel e as suítes de teste de contrato. É isso que permite trabalhar em paralelo. Depois vêm **3 rodadas de complexidade crescente** (baixa, média, alta). Em cada uma, cada pessoa faz **uma parte** de custo parecido. Dentro de uma rodada nenhuma parte usa código da outra: só usa o que veio da Rodada 0 ou de rodadas anteriores, já revisado. Cada parte publica sua interface em Python (modelos, funções de serviço e exceções exportadas) e é testada com dados falsos (fábricas, `force_login`, `mock.patch`, relógio injetado). Por isso ninguém espera o código do outro.

**Adaptação do contrato para Django:** "bloqueia" significa se a função faz I/O síncrono no banco. "Concorrência" diz o que acontece com duas requisições simultâneas, já que o Django atende requisições em paralelo. "Encerramento" diz o que fica gravado se a requisição ou o processo cair no meio da operação.

---

## 2. Visão geral

| Rodada | Nível | Gabriel | Felipe | Custo estimado |
|---|---|---|---|---|
| 0 | Contratos (em dupla) | Feita a dois | Feita a dois | ~3 h cada · ~350 linhas no total |
| 1 | Baixa | **1G — Acesso e painel** (login/logout, menu por papel, dashboard com registro de indicadores, 403/404, comando `criar_usuario`) | **1F — Infra e qualidade** (Docker/Compose, Ruff, pre-commit, pip-audit, cobertura ≥ 95 %, GitHub Actions, settings por variável de ambiente, `/saude/`) | 1G: 11 h · ~500 linhas<br>1F: 10 h · ~350 linhas |
| 2 | Média | **2G — Condomínio e comunicados** (HU01, HU02, perfil do morador, HU06) | **2F — Ocorrências e manutenção** (HU03, HU04, HU07, HU08) | 2G: 20 h · ~950 linhas<br>2F: 21 h · ~1.000 linhas |
| 3 | Alta | **3G — Áreas comuns e reservas** (HU05, cadastro de áreas, sobreposição sob concorrência) | **3F — Visitantes** (HU09, HU10, máquina de estados entrada/saída sob concorrência) | 3G: 16 h · ~800 linhas<br>3F: 16 h · ~800 linhas |
| — | Integração | E2E (metade) | E2E (metade) + `popular_demo` | ~4 h cada |
| **Total** | | **47 h** de partes (+7 h em comum) | **47 h** de partes (+7 h em comum) | Diferença: 0 % no total; ≤ 10 % por rodada |

**Critério de custo.** As horas estimadas somam quatro coisas: (a) número de critérios de aceitação das HUs (~0,8 h cada, incluindo o teste); (b) telas (~1,5 h por lista, formulário ou detalhe com template); (c) regras críticas (+2 h cada para sobreposição, transição de estado concorrente e privacidade); (d) configuração sem HU (infra, CI) estimada direto. As linhas incluem testes, que são cerca de 45 % do total, como pede a meta de cobertura de 95 %. A 1F tem menos linhas e as mesmas horas porque Docker e CI tomam tempo de tentativa e erro, não de digitação.

---

## 3. Detalhe de cada parte

### Rodada 0 — Contratos (em dupla, pair programming, antes de tudo)

**Cria:** `condohub/` (projeto), os apps vazios `core`, `contas`, `dashboard`, `condominio`, `comunicados`, `ocorrencias`, `manutencao`, `reservas` e `visitantes`, cada um com `urls.py` vazio já incluído no `urls.py` raiz. Também cria `templates/base.html` mínimo e `pyproject.toml` com uv.

**Por que em dupla:** o `AUTH_USER_MODEL` precisa existir antes da primeira migração, e todo o resto depende dele e das exceções. Fazendo isso juntos, os conflitos de merge em `settings.py` e `urls.py` deixam de existir.

**Settings já fechados na Rodada 0:** `AUTH_USER_MODEL = "contas.Usuario"`, `LANGUAGE_CODE = "pt-br"`, `TIME_ZONE = "America/Recife"`, `USE_TZ = True`, `LOGIN_URL = "contas:login"`, `LOGIN_REDIRECT_URL = "dashboard:inicio"`, SQLite com `OPTIONS = {"transaction_mode": "IMMEDIATE", "timeout": 5}` e `TEST = {"NAME": BASE_DIR / "test_db.sqlite3"}`. O banco de teste em arquivo é necessário para os testes de concorrência das rodadas 2 e 3.

```python
# contas/models.py — dono: dupla (mudança exige acordo dos dois)
from django.contrib.auth.models import AbstractUser
from django.db import models


class Papel(models.TextChoices):
    SINDICO = "SINDICO", "Síndico"
    FUNCIONARIO = "FUNCIONARIO", "Funcionário"
    MORADOR = "MORADOR", "Morador"


class Usuario(AbstractUser):
    """Usuário autenticável com exatamente um papel (RAD §2, §4.1)."""

    papel = models.CharField(max_length=12, choices=Papel.choices)
    telefone = models.CharField(max_length=20, blank=True)
```

```python
# core/excecoes.py — dono: dupla
from django.core.exceptions import PermissionDenied
from django.http import Http404


class ErroCondoHub(Exception):
    """Base de todos os erros de domínio do CondoHub."""


class PermissaoNegada(ErroCondoHub, PermissionDenied):
    """O papel do ator não permite a operação. O Django responde HTTP 403 (RAD §4.1)."""


class NaoEncontrado(ErroCondoHub, Http404):
    """Registro inexistente OU pertencente a outro morador.
    Responde 404 nos dois casos para não revelar que o registro existe (RAD §4.4)."""


class DadosInvalidos(ErroCondoHub):
    """Violação de validação ou regra de negócio. A view reexibe o formulário com as mensagens.
    erros: {nome_do_campo: mensagem}; use "__all__" para erro que não é de um campo."""

    def __init__(self, erros: dict[str, str]):
        super().__init__(erros)
        self.erros = erros
```

```python
# core/permissoes.py — dono: dupla (implementação completa já na Rodada 0, ~30 linhas)
from django.contrib.auth.mixins import LoginRequiredMixin
from contas.models import Papel, Usuario


def exigir_papel(usuario: Usuario, *papeis: Papel) -> None:
    """Primeira linha de toda função de serviço que muda ou lê dados restritos.
    Bloqueia: não (só lê atributos em memória).
    Concorrência: segura (sem estado).
    Erros: PermissaoNegada se o usuário é anônimo, está inativo ou tem papel fora de `papeis`.
    Encerramento: sem efeito colateral.
    """


class PapelRequeridoMixin(LoginRequiredMixin):
    """Para views baseadas em classe. Anônimo → 302 para o login; papel fora da lista → 403.
    Mesmo acessando a URL direto (RAD §4.1).
    papeis_permitidos: obrigatório; vazio → ImproperlyConfigured na primeira requisição.
    Bloqueia: não. Concorrência: segura. Encerramento: sem efeito.
    """

    papeis_permitidos: tuple[Papel, ...] = ()
```

```python
# core/painel.py — CONTRATO na Rodada 0, IMPLEMENTAÇÃO na parte 1G
from dataclasses import dataclass
from typing import Protocol
from contas.models import Papel, Usuario


@dataclass(frozen=True)
class Indicador:
    rotulo: str  # ex.: "Ocorrências abertas"
    valor: int | str
    url: str | None = None  # link para a lista correspondente


@dataclass(frozen=True)
class ItemMenu:
    rotulo: str
    url_name: str  # ex.: "ocorrencias:lista"
    papeis: frozenset[Papel]  # quem vê o item


class ProvedorIndicadores(Protocol):
    def indicadores(self, usuario: Usuario) -> list[Indicador]:
        """Indicadores que esse usuário pode ver; lista vazia se o papel não vê nada.
        Bloqueia: sim (consulta o banco).
        Concorrência: só leitura, segura.
        Erros: não deve levantar; exceção aqui é bug (o painel não a captura).
        Encerramento: sem efeito.
        """


def registrar_provedor(nome: str, provedor: ProvedorIndicadores) -> None:
    """Chamar apenas em AppConfig.ready() de cada app.
    Bloqueia: não. Concorrência: NÃO é thread-safe; é seguro porque só roda na inicialização.
    Erros: ValueError se `nome` já estiver registrado.
    Encerramento: o registro dura enquanto o processo durar.
    """


def registrar_menu(item: ItemMenu) -> None:
    """Mesmas regras de registrar_provedor. ValueError se url_name já estiver registrado."""


def provedores() -> list[tuple[str, ProvedorIndicadores]]:
    """Em ordem de registro. Bloqueia: não. Concorrência: leitura segura após a inicialização."""


def menu_para(usuario: Usuario) -> list[ItemMenu]:
    """Itens visíveis ao papel do usuário. Anônimo → []. Bloqueia: não."""
```

```python
# core/testes/ — dono: dupla. Suítes que testam QUALQUER implementação.
# fabricas.py
def criar_usuario(papel: Papel = Papel.MORADOR, **campos) -> Usuario:
    """Usuário falso com username único e senha "senha-teste-123"."""


# contratos.py
class ContratoAcesso:
    """Mixin de TestCase. A subclasse define `url` e `papeis_permitidos` e ganha:
    test_anonimo_redireciona_para_login (302 → LOGIN_URL),
    test_papeis_permitidos_recebem_200, test_papeis_negados_recebem_403."""

    url: str
    papeis_permitidos: set[Papel]
    metodo: str = "get"


class ContratoProvedor:
    """Mixin de TestCase. A subclasse define `provedor` e ganha:
    test_devolve_lista_de_indicador_para_cada_papel, test_nao_levanta_com_banco_vazio,
    test_registrado_no_painel (o nome aparece em core.painel.provedores())."""

    provedor: ProvedorIndicadores


# matriz_acesso.py — cenários pedido/resposta: (url_name, método, papel) → status esperado.
# A Rodada 0 escreve a matriz INTEIRA a partir do RAD §2; cada parte transforma as suas linhas em testes.
```

**Entregas da Rodada 0:** os itens acima, `uv.lock`, um teste verde (`test_usuario_tem_papel`) e a primeira migração de `contas`.

---

### Parte 1G — Acesso e painel (Gabriel · Rodada 1 · baixa · 11 h · ~500 linhas)

**Cria/mexe:** `contas/` (views, urls, templates, `servicos.py`, `management/commands/criar_usuario.py`), `dashboard/` (tudo), `core/painel.py` (implementação), `templates/base.html` (menu e mensagens, **sem mudar os nomes dos blocos**), `templates/403.html` e `templates/404.html`.

**Precisa entender:** RAD §2 (perfis), §4.1 (controle de acesso), §6 (dashboard por perfil). Conceitos: `django.contrib.auth` (`LoginView`, `LogoutView` só com POST desde o Django 5), sessões, `AppConfig.ready()`, context processors, `handler403`/`handler404`.

**Entregas:**
- Login e logout, com redirecionamento para `dashboard:inicio`.
- `core/painel.py` implementado: registros, `menu_para` e erros de duplicidade.
- Context processor `menu` que injeta `menu_para(request.user)` em todo template.
- `dashboard:inicio`: cards de todos os provedores para o papel logado, com mensagem quando não há indicadores.
- 403/404 próprios.
- Serviço e comando `criar_usuario` (provisório para síndico e funcionário; ver Pontos em aberto, item 3).
- Um provedor próprio, `contas`, com o indicador "Moradores cadastrados", visível só ao síndico.

**Testes obrigatórios:**
- Login com credenciais certas → 302 para o painel. Senha errada → 200 com erro e sem sessão. Usuário inativo não entra.
- `GET` no logout → 405. `POST` → sessão encerrada.
- Painel anônimo → 302 para o login.
- Painel com 2 **provedores falsos**, um que só fala com o síndico e outro que só fala com o morador: cada papel vê apenas o seu.
- `registrar_provedor` com nome repetido → `ValueError`. `menu_para(anônimo)` → `[]`.
- Menu do funcionário não contém item de papel `{SINDICO}`.
- `criar_usuario` com username repetido → `DadosInvalidos({"username": …})`. Senha fraca → `DadosInvalidos({"senha": …})`. Comando sem `--papel` → erro de CLI.
- URL inexistente → template 404 próprio.

```python
# contas/servicos.py
def criar_usuario(
    username: str, senha: str, papel: Papel, *, nome: str = "", email: str = "", telefone: str = ""
) -> Usuario:
    """Cria conta ativa com senha validada por AUTH_PASSWORD_VALIDATORS.
    Bloqueia: sim (INSERT).
    Concorrência: segura; a unicidade do username é garantida pelo banco
                  (IntegrityError é convertido em DadosInvalidos).
    Erros: DadosInvalidos({"username": "Já existe."}), DadosInvalidos({"senha": <mensagens>}),
           DadosInvalidos({"papel": "Papel inválido."}).
    Encerramento: atômica; se cair no meio, nada é gravado.
    """


# URLs públicas: "contas:login", "contas:logout", "dashboard:inicio".
# Comando: uv run python manage.py criar_usuario <username> --papel SINDICO|FUNCIONARIO [--email ...]
```

---

### Parte 1F — Infra e qualidade (Felipe · Rodada 1 · baixa · 10 h · ~350 linhas)

**Cria/mexe:** `Dockerfile`, `compose.yaml`, `docker/entrypoint.sh`, `.github/workflows/ci.yml`, `.pre-commit-config.yaml`, seções `[tool.ruff]` e `[tool.coverage]` e o grupo `dev` do `pyproject.toml`, `condohub/settings.py` (variáveis de ambiente, estáticos), `condohub/saude.py`, `README.md` (como rodar).

**Precisa entender:** RAD §5 (tecnologias) e o critério de cobertura acima de 95 %. Conceitos: `uv sync --locked`, imagens multi-stage, volume para o arquivo SQLite, `collectstatic`, `coverage run`/`coverage report --fail-under`, hooks do pre-commit, matriz e cache no GitHub Actions.

**Entregas:**
- `docker compose up` sobe a aplicação em `localhost:8000` com migração automática e o banco num volume.
- Settings lidos do ambiente: `DJANGO_SECRET_KEY` (obrigatório se `DEBUG=0`), `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`.
- Pre-commit com `ruff check --fix` e `ruff format`.
- CI em todo PR com quatro passos: (1) `uv sync --locked`, (2) `ruff check` + `ruff format --check`, (3) `coverage run manage.py test` + `coverage report --fail-under=95`, (4) `pip-audit`.
- Exclusões de cobertura combinadas na Rodada 0: `migrations/`, `manage.py`, `asgi.py`, `wsgi.py`.
- Endpoint `/saude/`.
- `CODEOWNERS` conforme a tabela de responsabilidade.

**Testes obrigatórios (peças falsas: só o esqueleto da Rodada 0):**
- `/saude/` → 200 `{"status": "ok", "banco": "ok"}`.
- Com o cursor do banco quebrado via `mock.patch` → 503 `{"banco": "erro"}`.
- Settings com `DJANGO_DEBUG=0` e sem `DJANGO_SECRET_KEY` → `ImproperlyConfigured` (testar recarregando o módulo com `mock.patch.dict(os.environ)`).
- `DJANGO_ALLOWED_HOSTS="a.com,b.com"` → lista com 2 hosts.
- Um PR de teste com um erro de Ruff proposital → CI vermelho. Outro com cobertura em 94 % → CI vermelho (anexar os prints no PR).
- `docker compose up` seguido de `curl /saude/` → 200 (passo opcional no CI ou checklist manual no PR).

```python
# condohub/saude.py
def saude(request) -> JsonResponse:
    """GET /saude/ (name="saude"). Não exige login.
    Bloqueia: sim (executa SELECT 1).
    Concorrência: segura (só leitura).
    Erros: nunca levanta. Se o banco falhar → HTTP 503 {"status": "erro", "banco": "erro"}.
    Encerramento: não mantém conexão aberta além da requisição.
    """


# Contrato de ambiente (README):
#   DJANGO_SECRET_KEY  obrigatória quando DJANGO_DEBUG=0
#   DJANGO_DEBUG       "1" ou "0" (padrão "0")
#   DJANGO_ALLOWED_HOSTS  separado por vírgula (padrão "localhost,127.0.0.1")
#   DJANGO_DB_PATH     caminho do arquivo SQLite (padrão BASE_DIR/db.sqlite3; no Docker, /data/db.sqlite3)
# Contrato de CI: o job "ci" é check obrigatório para merge na main.
```

---

### Parte 2G — Condomínio e comunicados (Gabriel · Rodada 2 · média · 20 h · ~950 linhas)

**Cria/mexe:** `condominio/` (`models.py`, `servicos.py`, `excecoes.py`, `forms.py`, `views.py`, templates, `apps.py` com provedor e menu) e `comunicados/` (idem).

**Precisa entender:** RAD §1.1 (moradores/apartamentos, comunicados), §2.1, §2.3 ("consultar suas informações e o apartamento"), HU01, HU02, HU06, §4.2. Conceitos: `UniqueConstraint`, `on_delete=PROTECT`, `IntegrityError` dentro de `transaction.atomic`, `ModelForm` com erros vindos do serviço, `ordering`.

**Entregas:**
- CRUD (sem exclusão) de apartamentos e moradores, só para o síndico.
- O cadastro de morador cria a conta (`contas.servicos.criar_usuario` com papel `MORADOR`) e o vínculo numa única transação. Ver Pontos em aberto, item 4.
- Página "Meu cadastro" do morador.
- `apartamento_do_morador`, que é o contrato usado pela 3F.
- Publicação e listagem de comunicados.
- Provedores: "Apartamentos" e "Moradores" para o síndico; "Comunicados recentes" para todos.
- Itens de menu.

**Testes obrigatórios (peças falsas: `criar_usuario` da fábrica, `force_login`):**
- HU01: cadastro válido cria `Usuario(papel=MORADOR)` e `Morador` → redireciona para a lista.
- HU01: `apartamento_id=9999` → `ApartamentoInexistente` com mensagem no formulário e **nenhum** `Usuario` criado (rollback).
- HU01/HU02: morador ou funcionário fazendo POST direto na URL de cadastro → 403 (`ContratoAcesso`).
- HU02: `("A", "101")` duas vezes → `ApartamentoDuplicado`. `(" a ", "101")` depois de `("A", "101")` → duplicado (normalização). `("", "101")` duas vezes → duplicado (prova de que o bloco vazio não é `NULL`).
- HU02: atualizar apto para uma combinação que já existe → `ApartamentoDuplicado`.
- Concorrência: 2 threads cadastram `("B", "202")` ao mesmo tempo (`TransactionTestCase` + `threading.Barrier`) → exatamente 1 sucesso e 1 `ApartamentoDuplicado`.
- `apartamento_do_morador(síndico)` → `PermissaoNegada`.
- "Meu cadastro" do morador mostra o próprio apto e nunca o de outro.
- HU06: título vazio → `DadosInvalidos({"titulo": …})`. Listagem em ordem decrescente de `publicado_em`, com desempate por `-id`. Morador publicando → 403. `publicado_em` exibido.
- `ContratoProvedor` para os dois provedores.

```python
# condominio/models.py
class Apartamento(models.Model):
    bloco = models.CharField(max_length=10, blank=True, default="")  # "" = sem bloco. NUNCA NULL:
    numero = models.CharField(max_length=10)  # NULL faria a unicidade falhar

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["bloco", "numero"], name="apartamento_bloco_numero_unico"
            )
        ]


class Morador(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.PROTECT, related_name="morador")
    apartamento = models.ForeignKey(Apartamento, on_delete=models.PROTECT, related_name="moradores")


# condominio/excecoes.py
class ApartamentoDuplicado(
    DadosInvalidos
): ...  # erros={"__all__": "Já existe o apartamento <bloco> <numero>."}


class ApartamentoInexistente(
    DadosInvalidos
): ...  # erros={"apartamento": "Apartamento não cadastrado."}


# condominio/servicos.py — todas: Bloqueia: sim (banco). Encerramento: atômicas (rollback total se cair no meio).
def cadastrar_apartamento(ator: Usuario, numero: str, bloco: str = "") -> Apartamento:
    """Normaliza strip() e upper() em bloco e número.
    Concorrência: segura; a constraint do banco decide entre duas inserções simultâneas.
    Erros: PermissaoNegada (não síndico), DadosInvalidos({"numero": ...}) se vazio, ApartamentoDuplicado."""


def atualizar_apartamento(
    ator: Usuario, apartamento_id: int, numero: str, bloco: str = ""
) -> Apartamento:
    """Concorrência: última escrita vence; a unicidade continua garantida pela constraint.
    Erros: PermissaoNegada, NaoEncontrado, ApartamentoDuplicado, DadosInvalidos."""


def listar_apartamentos(ator: Usuario) -> QuerySet[Apartamento]:
    """Só síndico (PermissaoNegada). Ordenado por bloco e número. Só leitura."""


def cadastrar_morador(
    ator: Usuario,
    *,
    nome: str,
    email: str,
    telefone: str,
    apartamento_id: int,
    username: str,
    senha_inicial: str,
) -> Morador:
    """Cria Usuario(MORADOR) e Morador na MESMA transação.
    Concorrência: segura (constraints de username e da FK).
    Erros: PermissaoNegada, ApartamentoInexistente, DadosInvalidos (nome vazio, username repetido, senha fraca)."""


def atualizar_morador(
    ator: Usuario,
    morador_id: int,
    *,
    nome: str | None = None,
    email: str | None = None,
    telefone: str | None = None,
    apartamento_id: int | None = None,
) -> Morador:
    """None = não altera. Concorrência: última escrita vence.
    Erros: PermissaoNegada, NaoEncontrado, ApartamentoInexistente."""


def listar_moradores(ator: Usuario, apartamento_id: int | None = None) -> QuerySet[Morador]:
    """Só síndico. Só leitura."""


def apartamento_do_morador(usuario: Usuario) -> Apartamento:
    """CONTRATO USADO PELA 3F (congelado ao fim da Rodada 2).
    Bloqueia: sim (1 SELECT). Concorrência: só leitura, segura.
    Erros: PermissaoNegada se usuario.papel != MORADOR; NaoEncontrado se o morador não tem vínculo.
    Encerramento: sem efeito."""


# comunicados/models.py
class Comunicado(models.Model):
    titulo = models.CharField(max_length=150)
    conteudo = models.TextField()
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    publicado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-publicado_em", "-id"]


# comunicados/servicos.py
def publicar_comunicado(ator: Usuario, titulo: str, conteudo: str) -> Comunicado:
    """Bloqueia: sim. Concorrência: segura (só INSERT). Encerramento: atômica.
    Erros: PermissaoNegada (não síndico, HU06.5), DadosInvalidos({"titulo"|"conteudo": ...}) se vazio."""


def listar_comunicados(ator: Usuario) -> QuerySet[Comunicado]:
    """Todos os papéis autenticados (provisório; ver Pontos em aberto, item 9). Mais recentes primeiro. Só leitura.
    Erros: PermissaoNegada se anônimo."""
```

---

### Parte 2F — Ocorrências e manutenção (Felipe · Rodada 2 · média · 21 h · ~1.000 linhas)

**Cria/mexe:** `ocorrencias/` e `manutencao/` (`models.py`, `servicos.py`, `excecoes.py`, `forms.py`, `views.py`, templates, `apps.py` com provedor e menu).

**Precisa entender:** RAD §1.1 (ocorrências, manutenção), §2.1 a §2.3, HU03, HU04, HU07, HU08, §4.2 (vínculo ao responsável), §4.4 (privacidade). Conceitos: `TextChoices` como máquina de estados, `QuerySet.filter(...).update(...)` como "compare-and-set", filtro via querystring (`?situacao=`), `get_queryset` por papel.

**Entregas:**
- Morador registra ocorrência, com autor identificado automaticamente e estado inicial **Aberta**.
- Lista "Minhas ocorrências" com título, data de abertura e estado.
- Lista geral para síndico e funcionário.
- Síndico altera o estado (Aberta → Em andamento → Resolvida; provisório, ver Pontos em aberto, item 8).
- Funcionário registra e atualiza serviços.
- Síndico e funcionário listam serviços com filtro por situação, abrem detalhes e veem o histórico de concluídos.
- Provedores: "Minhas ocorrências abertas" (morador), "Ocorrências abertas" (síndico/funcionário), "Serviços pendentes" (síndico/funcionário).
- Itens de menu.

**Testes obrigatórios (peças falsas: usuários da fábrica com `force_login`):**
- HU03: registro sem título ou sem descrição → erro no formulário e nada gravado. Registro válido → `estado == ABERTA` e `autor == request.user`. Campo `autor` forjado no POST é **ignorado**.
- HU03: funcionário ou síndico registrando → 403.
- HU04: morador A lista só as suas. Morador A abrindo `/ocorrencias/<id de B>/` → **404**. Síndico vê todas.
- HU04.5: `alterar_estado` ABERTA→EM_ANDAMENTO→RESOLVIDA ok. RESOLVIDA→ABERTA → `TransicaoInvalida`. Morador ou funcionário alterando → 403.
- Concorrência: duas alterações com o mesmo `estado_esperado=ABERTA` → uma passa e a outra recebe `TransicaoInvalida` ("alterada por outra pessoa").
- HU07: descrição vazia → erro. `responsavel == request.user`. Situações válidas = 3 valores; valor fora da lista → erro. Morador registrando → 403.
- HU08: `?situacao=CONCLUIDO` filtra. `?situacao=XYZ` → lista sem filtro e sem erro 500. A lista mostra descrição, data, responsável e situação. Serviço concluído continua na lista.
- `ContratoAcesso` em todas as URLs e `ContratoProvedor` nos três provedores.

```python
# ocorrencias/models.py
class EstadoOcorrencia(models.TextChoices):
    ABERTA = "ABERTA", "Aberta"
    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
    RESOLVIDA = "RESOLVIDA", "Resolvida"


class Ocorrencia(models.Model):
    titulo = models.CharField(max_length=150)
    descricao = models.TextField()
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="ocorrencias")
    estado = models.CharField(
        max_length=12, choices=EstadoOcorrencia.choices, default=EstadoOcorrencia.ABERTA
    )
    aberta_em = models.DateTimeField(default=timezone.now)
    atualizada_em = models.DateTimeField(auto_now=True)


TRANSICOES: dict[str, set[str]] = {  # provisório (Pontos em aberto, item 8)
    "ABERTA": {"EM_ANDAMENTO", "RESOLVIDA"},
    "EM_ANDAMENTO": {"RESOLVIDA"},
    "RESOLVIDA": set(),
}


# ocorrencias/excecoes.py
class TransicaoInvalida(
    DadosInvalidos
): ...  # {"estado": "Não é possível ir de X para Y."} ou "alterada por outra pessoa"


# ocorrencias/servicos.py — todas: Bloqueia: sim (banco). Encerramento: atômicas.
def registrar_ocorrencia(ator: Usuario, titulo: str, descricao: str) -> Ocorrencia:
    """Só MORADOR. autor=ator; estado=ABERTA.
    Concorrência: segura (só INSERT).
    Erros: PermissaoNegada, DadosInvalidos({"titulo"|"descricao": "Obrigatório."})."""


def listar_ocorrencias(ator: Usuario, estado: str | None = None) -> QuerySet[Ocorrencia]:
    """MORADOR: só autor=ator. SINDICO/FUNCIONARIO: todas. Ordem: -aberta_em.
    estado inválido → ignorado. Só leitura. Erros: PermissaoNegada se anônimo."""


def obter_ocorrencia(ator: Usuario, ocorrencia_id: int) -> Ocorrencia:
    """Erros: NaoEncontrado se não existe OU se o ator é morador e não é o autor (RAD §4.4)."""


def alterar_estado(
    ator: Usuario, ocorrencia_id: int, novo_estado: str, estado_esperado: str
) -> Ocorrencia:
    """Só SINDICO.
    Concorrência: segura. Compare-and-set em
        Ocorrencia.objects.filter(id=..., estado=estado_esperado).update(estado=novo_estado);
    0 linhas afetadas → alguém mudou antes → TransicaoInvalida.
    Erros: PermissaoNegada, NaoEncontrado, TransicaoInvalida."""


# manutencao/models.py
class SituacaoServico(models.TextChoices):
    PENDENTE = "PENDENTE", "Pendente"
    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
    CONCLUIDO = "CONCLUIDO", "Concluído"


class ServicoManutencao(models.Model):
    descricao = models.TextField()
    data = models.DateField()
    situacao = models.CharField(
        max_length=12, choices=SituacaoServico.choices, default=SituacaoServico.PENDENTE
    )
    responsavel = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="servicos")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)


# manutencao/servicos.py — todas: Bloqueia: sim. Encerramento: atômicas.
def registrar_servico(
    ator: Usuario, descricao: str, data: date, situacao: str = SituacaoServico.PENDENTE
) -> ServicoManutencao:
    """Só FUNCIONARIO. responsavel=ator. Concorrência: segura (INSERT).
    Erros: PermissaoNegada, DadosInvalidos({"descricao": ...} | {"situacao": ...})."""


def atualizar_servico(
    ator: Usuario,
    servico_id: int,
    *,
    descricao: str | None = None,
    data: date | None = None,
    situacao: str | None = None,
) -> ServicoManutencao:
    """Só FUNCIONARIO (qualquer funcionário; provisório, ver Pontos em aberto, item 11).
    Concorrência: última escrita vence (aceitável: sem regra de transição no RAD).
    Erros: PermissaoNegada, NaoEncontrado, DadosInvalidos."""


def listar_servicos(ator: Usuario, situacao: str | None = None) -> QuerySet[ServicoManutencao]:
    """SINDICO e FUNCIONARIO. Ordem: -data, -id. situacao inválida → sem filtro. Só leitura.
    Erros: PermissaoNegada (morador)."""


def obter_servico(ator: Usuario, servico_id: int) -> ServicoManutencao:
    """SINDICO e FUNCIONARIO. Erros: PermissaoNegada, NaoEncontrado."""
```

---

### Parte 3G — Áreas comuns e reservas (Gabriel · Rodada 3 · alta · 16 h · ~800 linhas)

**Cria/mexe:** `reservas/` (`models.py`, `servicos.py`, `excecoes.py`, `forms.py`, `views.py`, templates, `apps.py`).

**Precisa entender:** RAD §1.1 (reservas), §2.1 ("gerenciar informações das áreas comuns", "consultar reservas"), §2.3, HU05, §4.3, §4.4. Conceitos: sobreposição de intervalos semiabertos (`inicio < outro_fim AND fim > outro_inicio`), `transaction.atomic` com SQLite em modo `IMMEDIATE` (o lock de escrita é pego no início da transação, então o "verifica e insere" não sofre corrida), `TransactionTestCase` com threads, `timezone.localdate()`.

**Entregas:**
- Síndico cadastra, edita e ativa/desativa áreas comuns.
- Morador vê as áreas ativas e os horários ocupados de uma área numa data.
- Morador reserva, com confirmação automática quando não há conflito (HU05.3).
- "Minhas reservas" para o morador e lista geral, com filtro por área e data, para o síndico.
- Provedores: "Minhas próximas reservas" (morador) e "Reservas hoje" (síndico).
- Itens de menu.

**Testes obrigatórios (peças falsas: fábrica de usuários e relógio fixo via `mock.patch("reservas.servicos.timezone.localdate")`):**
- HU05.5: `fim == inicio` → `IntervaloInvalido`. `fim < inicio` → `IntervaloInvalido`.
- HU05.4: existe 10:00–12:00. Pedidos 11:00–13:00, 09:00–10:30, 10:00–12:00 e 09:00–13:00 → `ConflitoDeHorario`. Pedido 12:00–14:00 → **ok** (adjacente, provisório). Mesma faixa em **outra área** → ok. Mesma faixa em **outra data** → ok.
- Concorrência: 5 threads pedem 10:00–12:00 na mesma área e data (`Barrier`) → exatamente 1 `Reserva` no banco e 4 `ConflitoDeHorario`.
- Área inativa → `AreaIndisponivel`. Área inexistente → 404.
- Data no passado → `IntervaloInvalido` (provisório).
- HU05.6 e §4.4: morador A não vê reservas de B em "Minhas reservas". O síndico vê todas.
- `horarios_ocupados` devolve os intervalos ordenados **sem** dizer quem reservou (privacidade).
- Funcionário reservando → 403. Morador cadastrando área → 403. Nome de área duplicado → `DadosInvalidos`.

```python
# reservas/models.py
class AreaComum(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    descricao = models.TextField(blank=True)
    ativa = models.BooleanField(default=True)


class Reserva(models.Model):
    """Toda reserva gravada está CONFIRMADA (confirmação automática, RAD §4.3)."""

    area = models.ForeignKey(AreaComum, on_delete=models.PROTECT, related_name="reservas")
    morador = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="reservas")
    data = models.DateField()
    inicio = models.TimeField()
    fim = models.TimeField()
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fim__gt=models.F("inicio")), name="reserva_fim_depois_do_inicio"
            )
        ]
        indexes = [models.Index(fields=["area", "data"])]


# reservas/excecoes.py
class IntervaloInvalido(
    DadosInvalidos
): ...  # {"fim": "Término deve ser depois do início."} | {"data": "Data passada."}


class ConflitoDeHorario(DadosInvalidos): ...  # {"__all__": "Horário indisponível nesta área."}


class AreaIndisponivel(DadosInvalidos): ...  # {"area": "Área desativada."}


# reservas/servicos.py — todas: Bloqueia: sim (banco). Encerramento: atômicas.
def cadastrar_area(ator: Usuario, nome: str, descricao: str = "") -> AreaComum:
    """Só SINDICO. Concorrência: segura (unique no banco).
    Erros: PermissaoNegada, DadosInvalidos({"nome": "Já existe."|"Obrigatório."})."""


def atualizar_area(
    ator: Usuario,
    area_id: int,
    *,
    nome: str | None = None,
    descricao: str | None = None,
    ativa: bool | None = None,
) -> AreaComum:
    """Só SINDICO. Desativar NÃO cancela reservas já feitas (provisório).
    Concorrência: última escrita vence. Erros: PermissaoNegada, NaoEncontrado, DadosInvalidos."""


def listar_areas(ator: Usuario, apenas_ativas: bool = True) -> QuerySet[AreaComum]:
    """Qualquer autenticado. Morador sempre recebe só as ativas. Só leitura."""


def horarios_ocupados(ator: Usuario, area_id: int, data: date) -> list[tuple[time, time]]:
    """Intervalos ocupados, ordenados, SEM identificar o morador.
    Só leitura (pode ficar desatualizado no instante seguinte; a garantia real está em `reservar`).
    Erros: NaoEncontrado."""


def reservar(ator: Usuario, area_id: int, data: date, inicio: time, fim: time) -> Reserva:
    """Só MORADOR. Valida o intervalo, depois verifica sobreposição e insere DENTRO da mesma transaction.atomic().
    Bloqueia: sim, e pode ESPERAR até 5 s pelo lock de escrita do SQLite (modo IMMEDIATE);
              se o tempo acabar, propaga OperationalError (a view responde "tente novamente").
    Concorrência: segura. Duas reservas sobrepostas simultâneas → uma grava, a outra recebe ConflitoDeHorario.
    Sobreposição: [inicio, fim) semiaberto; encostar (12:00 com 12:00) não conflita.
    Erros: PermissaoNegada, NaoEncontrado (área), AreaIndisponivel, IntervaloInvalido, ConflitoDeHorario.
    Encerramento: atômica; se cair no meio, nenhuma reserva parcial."""


def listar_reservas(
    ator: Usuario, *, area_id: int | None = None, data: date | None = None
) -> QuerySet[Reserva]:
    """MORADOR: só as suas. SINDICO: todas. FUNCIONARIO: PermissaoNegada (RAD não prevê).
    Ordem: data, inicio. Só leitura."""
```

---

### Parte 3F — Visitantes (Felipe · Rodada 3 · alta · 16 h · ~800 linhas)

**Cria/mexe:** `visitantes/` (`models.py`, `servicos.py`, `excecoes.py`, `forms.py`, `views.py`, templates, `apps.py`).

**Usa (de rodada anterior):** `condominio.servicos.apartamento_do_morador` (2G). Nos testes unitários, use um **falso** via `mock.patch("visitantes.servicos.apartamento_do_morador")`. Nos testes de integração, use o real.

**Precisa entender:** RAD §1.1 (visitantes), §2.2, §2.3, HU09, HU10, §4.4, §4.5. Conceitos: máquina de estados autorização → entrada aberta → saída, `UniqueConstraint(condition=...)` (índice parcial; garante no máximo uma entrada aberta), relógio injetável (`agora`), `timezone.localtime`.

**Entregas:**
- Morador autoriza visitante (nome e data prevista), com o apartamento definido **pelo servidor**.
- "Minhas autorizações".
- Funcionário consulta as autorizações do dia, registra a entrada (data e hora automáticas) e a saída.
- Histórico de acessos, com filtro por período, para síndico e funcionário.
- Provedores: "Visitantes no condomínio agora" (funcionário/síndico) e "Minhas autorizações futuras" (morador).
- Itens de menu.

**Testes obrigatórios:**
- HU09.2/4: POST com `apartamento=<outro id>` forjado → o campo é ignorado e a autorização fica no apto de `apartamento_do_morador` (falso devolve o apto X; asserção `autorizacao.apartamento == X`).
- HU09: falso de `apartamento_do_morador` levantando `NaoEncontrado` → a autorização **não** é criada. Nome vazio → erro. Data passada → `AutorizacaoInvalida`.
- HU09.5 e §4.4: morador A não vê autorizações de B.
- HU10.2/5: autorização para hoje → entrada ok, com `entrada_em == agora`. Autorização para amanhã → `EntradaNaoPermitida`. Autorização inexistente → 404.
- HU10.6: saída sem entrada aberta → `SaidaSemEntrada`. Segunda saída do mesmo registro → `SaidaSemEntrada`.
- Duas entradas seguidas da mesma autorização sem saída → `EntradaJaAberta`. Entrada, saída e nova entrada no mesmo dia → ok (provisório).
- Concorrência: 2 funcionários registram a entrada da mesma autorização ao mesmo tempo (`Barrier`) → 1 registro e 1 `EntradaJaAberta`. 2 saídas simultâneas → 1 ok e 1 `SaidaSemEntrada`.
- Virada do dia: autorização para D, entrada às 23:59 de D ok. Com o relógio falso em D+1 00:01, nova entrada → `EntradaNaoPermitida`.
- Morador registrando entrada → 403. Funcionário autorizando visitante → 403.

```python
# visitantes/models.py
class AutorizacaoVisita(models.Model):
    nome_visitante = models.CharField(max_length=120)
    data_prevista = models.DateField()
    apartamento = models.ForeignKey(
        Apartamento, on_delete=models.PROTECT, related_name="autorizacoes"
    )
    autorizado_por = models.ForeignKey(
        Usuario, on_delete=models.PROTECT, related_name="autorizacoes"
    )
    criada_em = models.DateTimeField(auto_now_add=True)


class RegistroAcesso(models.Model):
    autorizacao = models.ForeignKey(
        AutorizacaoVisita, on_delete=models.PROTECT, related_name="acessos"
    )
    entrada_em = models.DateTimeField()
    saida_em = models.DateTimeField(null=True, blank=True)
    entrada_por = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="+")
    saida_por = models.ForeignKey(
        Usuario, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["autorizacao"],
                condition=models.Q(saida_em__isnull=True),
                name="uma_entrada_aberta_por_autorizacao",
            )
        ]


# visitantes/excecoes.py
class AutorizacaoInvalida(
    DadosInvalidos
): ...  # {"data_prevista": "Data passada."} | {"nome_visitante": "Obrigatório."}


class EntradaNaoPermitida(DadosInvalidos): ...  # {"__all__": "Autorização não é válida para hoje."}


class EntradaJaAberta(DadosInvalidos): ...  # {"__all__": "Visitante já está no condomínio."}


class SaidaSemEntrada(DadosInvalidos): ...  # {"__all__": "Não há entrada em aberto."}


# visitantes/servicos.py — todas: Bloqueia: sim (banco). Encerramento: atômicas.
# `agora` é injetável para testes (relógio falso); None = timezone.now().
def autorizar_visitante(
    ator: Usuario, nome_visitante: str, data_prevista: date, agora: datetime | None = None
) -> AutorizacaoVisita:
    """Só MORADOR. apartamento = apartamento_do_morador(ator); NUNCA vem do formulário (HU09.2, HU09.4).
    Concorrência: segura (INSERT).
    Erros: PermissaoNegada, NaoEncontrado (morador sem vínculo), AutorizacaoInvalida."""


def listar_autorizacoes(ator: Usuario, data: date | None = None) -> QuerySet[AutorizacaoVisita]:
    """MORADOR: só autorizado_por=ator (provisório; ver Pontos em aberto, item 13). FUNCIONARIO/SINDICO: todas.
    Ordem: data_prevista, nome. Só leitura."""


def registrar_entrada(
    ator: Usuario, autorizacao_id: int, agora: datetime | None = None
) -> RegistroAcesso:
    """Só FUNCIONARIO. Válida se autorizacao.data_prevista == localtime(agora).date().
    Concorrência: segura. INSERT dentro de atomic; a constraint parcial transforma uma segunda entrada
                  simultânea em IntegrityError → EntradaJaAberta.
    Erros: PermissaoNegada, NaoEncontrado, EntradaNaoPermitida, EntradaJaAberta."""


def registrar_saida(
    ator: Usuario, registro_id: int, agora: datetime | None = None
) -> RegistroAcesso:
    """Só FUNCIONARIO. Compare-and-set:
        RegistroAcesso.objects.filter(id=..., saida_em__isnull=True).update(saida_em=agora, saida_por=ator)
    0 linhas → SaidaSemEntrada.
    Concorrência: segura (duas saídas simultâneas → só uma vale).
    Erros: PermissaoNegada, NaoEncontrado, SaidaSemEntrada."""


def historico_acessos(
    ator: Usuario, *, inicio: date | None = None, fim: date | None = None
) -> QuerySet[RegistroAcesso]:
    """SINDICO e FUNCIONARIO. Ordem: -entrada_em. Só leitura. Erros: PermissaoNegada (morador)."""


def visitantes_presentes(ator: Usuario) -> QuerySet[RegistroAcesso]:
    """Entradas com saida_em nulo. SINDICO e FUNCIONARIO. Só leitura."""
```

---

## 4. Regras para trabalhar sem depender um do outro

1. **O contrato é lei.** Assinaturas, exceções e `url_name` publicados acima só mudam com aviso no grupo **e** PR revisado pelo outro. O que vale é o contrato, não o código. Mudança em arquivo "dono: dupla" (Rodada 0) exige aprovação dos dois.
2. **Cada um mexe só nos próprios pacotes** (ver tabela 5, aplicada com `CODEOWNERS`). Precisa de algo no pacote do outro? Abra uma *issue* e use um falso enquanto isso.
3. **Arquivos compartilhados:** `pyproject.toml`/`uv.lock` (dependência nova = PR pequeno separado, com aviso), `settings.py` (dono: Felipe; Gabriel pede por PR) e `base.html` (dono: Gabriel; nomes de blocos congelados).
4. **Uma branch por parte:** `r1/acesso-painel`, `r1/infra`, `r2/condominio-comunicados`, `r2/ocorrencias-manutencao`, `r3/reservas`, `r3/visitantes`. Merge na `main` só por PR com CI verde.
5. **Toda regra no serviço, a view é fina.** Permissão e validação ficam em `servicos.py`, para que "acessar a URL direto" (§4.1) nunca passe por fora.
6. **Barreira entre rodadas:** a rodada N+1 só começa quando as **duas** partes da rodada N passaram no CI (cobertura ≥ 95 % no total) **e** na revisão cruzada.

---

## 5. Tabela de responsabilidade

| Pacote/pasta | Responsável | Parte |
|---|---|---|
| `contas/models.py`, `core/excecoes.py`, `core/permissoes.py`, `core/testes/` | Dupla | Rodada 0 |
| `condohub/urls.py` (raiz) | Dupla | Rodada 0 |
| `contas/` (exceto `models.py`) | Gabriel | 1G |
| `dashboard/`, `core/painel.py` (implementação), `templates/base.html`, `templates/403.html`, `templates/404.html` | Gabriel | 1G |
| `Dockerfile`, `compose.yaml`, `docker/`, `.github/`, `.pre-commit-config.yaml`, `README.md` | Felipe | 1F |
| `condohub/settings.py`, `condohub/saude.py`, seções de ferramentas do `pyproject.toml` | Felipe | 1F |
| `condominio/` | Gabriel | 2G |
| `comunicados/` | Gabriel | 2G |
| `ocorrencias/` | Felipe | 2F |
| `manutencao/` | Felipe | 2F |
| `reservas/` | Gabriel | 3G |
| `visitantes/` | Felipe | 3F |
| `tests_e2e/` | Dupla (metade cada; ver seção 7) | Integração |
| `core/management/commands/popular_demo.py` | Felipe | Integração |

**Cobertura funcional do RAD:** síndico §2.1 → 2G (moradores, apartamentos, comunicados), 2F (ocorrências, manutenção), 3G (áreas, reservas), 3F (histórico de visitantes), 1G e provedores (indicadores). Funcionário §2.2 → 2F, 3F, 1G (painel operacional). Morador §2.3 → 2G (dados e apartamento, comunicados), 2F, 3G, 3F. §4.1 → Rodada 0 e 1G. §5 → 1F. Toda funcionalidade tem dono.

---

## 6. Plano de integração

| Prioridade | Ajuste | Quando | Responsável |
|---|---|---|---|
| P0 | Esqueleto, `Usuario`/`Papel`, exceções, permissões, contrato de `core/painel.py`, settings fixos e `base.html` com blocos congelados | Antes da Rodada 1 | Dupla |
| P0 | Suítes de contrato `ContratoAcesso` e `ContratoProvedor`, fábrica `criar_usuario` e **matriz de acesso** completa (url × papel → status) tirada do RAD §2 | Antes da Rodada 1 | Dupla |
| P0 | Fechar os pontos em aberto 3, 4 e 15 (contas, cadastro de morador, critério de cobertura) | Antes da Rodada 1 | Dupla, com o professor se preciso |
| P1 | Revisão cruzada da Rodada 1: Felipe revisa 1G e Gabriel revisa 1F (contrato cumprido, testes verdes, CI cobrindo o código do outro) | Fim da Rodada 1 | Cruzado |
| P1 | **Primeiro encontro de código:** na Rodada 2, os módulos do Felipe registram provedores e menu no painel do Gabriel e o código do Gabriel roda no CI do Felipe. Teste `test_integracao_painel`: todos os provedores registrados, painel renderiza para os 3 papéis sem erro e cada um vê só o que pode | Fim da Rodada 2 (antes da Rodada 3) | Gabriel escreve, Felipe revisa |
| P1 | Fechar os pontos em aberto 7 a 11 (ocorrências, comunicados, manutenção) | Antes da Rodada 2 | Dupla |
| P1 | Congelar `apartamento_do_morador` com teste de contrato próprio (morador → apto; síndico → `PermissaoNegada`; sem vínculo → `NaoEncontrado`) | Fim da Rodada 2 | Gabriel |
| P1 | Teste de integração entre os dois: síndico cadastra morador (2G) → morador faz login (1G) → registra ocorrência (2F) → vê comunicado (2G) → síndico muda o estado (2F) | Fim da Rodada 2 | Felipe escreve, Gabriel revisa |
| P1 | Fechar os pontos em aberto 12 e 13 (reservas, visitantes) | Antes da Rodada 3 | Dupla |
| P1 | Revisão cruzada das Rodadas 2 e 3 com foco nos testes de concorrência (o Python não tem *race detector*; o equivalente aqui são testes com threads + `Barrier` em `TransactionTestCase`, rodados 20× com `--parallel 1` antes de aprovar) | Fim das Rodadas 2 e 3 | Cruzado |
| P2 | Lista final de indicadores do painel (ponto em aberto 14) | Antes da Rodada 2 | Gabriel propõe, Felipe aprova |
| P2 | Comando `popular_demo` (síndico, funcionário, 2 moradores, aptos, áreas, dados de exemplo) para a apresentação | Após a Rodada 3 | Felipe |
| P2 | E2E da seção 7 e verificação de cobertura ≥ 95 % na `main` | Após a Rodada 3 | Dupla |

---

## 7. Testes finais em conjunto (ponta a ponta)

O RAD **não tem plano de testes** (ver Pontos em aberto, item 2). Os testes abaixo cobrem os critérios de aceitação e as regras do §4. São escritos com `django.test.Client` (login real, sem `force_login`), em `tests_e2e/`, partindo de um banco vazio.

| # | Cenário (base no RAD) | Escreve |
|---|---|---|
| E1 | §4.1: percorrer a matriz de acesso inteira com login real; anônimo → 302, papel errado → 403 | Gabriel |
| E2 | HU02 + HU01: síndico cria apto A-101, tenta A-101 de novo (erro), cadastra morador no A-101, tenta morador no apto 9999 (erro) | Gabriel |
| E3 | HU06: síndico publica 2 comunicados; morador vê os dois do mais novo para o mais antigo; morador e funcionário não conseguem publicar | Gabriel |
| E4 | HU05 + §4.3: dois moradores; o 1º reserva 10–12 no salão; o 2º tenta 11–13 (erro) e 12–14 (ok); ninguém vê a reserva do outro; síndico vê as duas | Gabriel |
| E5 | HU03 + HU04 + §4.4: dois moradores registram ocorrências; cada um vê só a sua; acessar a do outro → 404; síndico move para Em andamento e depois Resolvida; o morador vê o novo estado | Felipe |
| E6 | HU07 + HU08: funcionário registra 3 serviços em situações diferentes; síndico filtra por Concluído e abre os detalhes | Felipe |
| E7 | HU09 + HU10 + §4.5: morador autoriza visitante para hoje; funcionário registra a entrada; segunda entrada (erro); saída; segunda saída (erro); visitante sem autorização (erro); síndico vê o histórico | Felipe |
| E8 | Dashboard: cada papel faz login e vê só os seus indicadores, com valores coerentes com E2 a E7 | Felipe |
| E9 | Infra: `docker compose up` em máquina limpa → `/saude/` 200 → login com usuário do `popular_demo` | Dupla (checklist manual) |

---

## 8. Pontos em aberto

O documento não decide estes pontos. Até a dupla decidir, vale a escolha provisória indicada; ela já está nos contratos e é fácil de trocar.

1. **Contexto ausente no pedido:** horas por pessoa, prazo e nível da dupla não foram informados. As estimativas supõem nível básico/intermediário em Django e ~54 h por pessoa (47 de partes + 7 em comum). Com o prazo, dá para fixar datas nas barreiras entre rodadas.
2. **Não há plano de testes no RAD.** Os E2E foram derivados dos critérios de aceitação. Confirmar com o professor se existe roteiro próprio.
3. **Criação das contas de síndico e funcionário.** O RAD não diz quem cria. *Provisório:* comando `criar_usuario` (1G) e Django Admin.
4. **Login do morador.** A HU01 pede só "nome, dados de contato e apartamento", mas o §4.1 exige autenticação. Quem define o username e a senha inicial? *Provisório:* o síndico define no cadastro (2G).
5. **Exclusão ou mudança de morador e apartamento.** O RAD fala em "cadastrar, consultar e atualizar", nunca em remover. O que fazer quando um morador se muda? *Provisório:* sem exclusão; só troca de apartamento.
6. **Bloco "quando aplicável" (HU02.1).** *Provisório:* bloco vazio = `""`, que conta na unicidade; normalização em maiúsculas.
7. **"Ocorrências privadas" (HU04.4)** sugere que existem ocorrências públicas, mas o RAD não define nenhuma. *Provisório:* toda ocorrência é visível só para o autor, o síndico e os funcionários.
8. **Estados da ocorrência.** A HU04.5 diz que o síndico atualiza o estado. O funcionário só consulta (§2.2)? Pode reabrir uma Resolvida? Pode pular de Aberta para Resolvida? *Provisório:* só o síndico; Aberta → Em andamento/Resolvida; Em andamento → Resolvida; sem reabertura.
9. **Funcionário vê comunicados?** A HU06.3 cita moradores; o §2.2 não cita comunicados. *Provisório:* todos os autenticados leem.
10. **Comunicados:** editar, excluir ou rascunho? O §2.1 diz "criar e publicar". *Provisório:* publicação imediata, sem edição.
11. **Manutenção.** A HU07 fala em "serviços realizados", mas existe o estado Pendente. Data futura é permitida? Um funcionário pode editar o serviço de outro? O síndico só consulta (HU08) ou também cria? *Provisório:* qualquer data; qualquer funcionário edita; o síndico só consulta.
12. **Reservas.** Horários encostados (12:00/12:00) conflitam? Existe cancelamento? Reserva no passado, antecedência mínima, duração máxima, reserva que atravessa a meia-noite? Desativar uma área cancela as reservas futuras? O síndico reserva? *Provisório:* encostar pode; sem cancelamento; sem passado; mesmo dia; desativar não cancela; só morador reserva.
13. **Visitantes.** A autorização vale só para a data exata? Permite várias entradas no mesmo dia? "Suas autorizações" (HU09.5) são as do morador ou as do apartamento, que pode ter vários moradores? Precisa de documento do visitante? *Provisório:* data exata; várias entradas, desde que cada uma tenha saída; as que o próprio morador criou; só o nome.
14. **Indicadores do dashboard (§2.1).** O RAD não lista quais são. *Provisório:* os definidos em cada parte.
15. **Cobertura acima de 95 %** "seguindo critérios do professor": por linhas ou ramos? O que pode ser excluído (migrations, settings)? Isso define o `fail_under` e o `omit` da 1F.
16. **"Consultar informações operacionais" (§2.2)** é vago. *Provisório:* o painel do funcionário (serviços pendentes, ocorrências abertas, visitantes presentes).
