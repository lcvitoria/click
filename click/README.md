# Relatórios de Inadimplência — Riosset Engenharia

Geração automática de relatórios de inadimplência a partir da API do Sienge,
com análise por IA (Google Gemini / Claude) e publicação via GitHub Pages.

## URL do relatório
**https://lcvitoria.github.io/click/**

---

## Configuração inicial

### 1. Secrets do repositório
Em **Settings → Secrets and variables → Actions**, cadastre:

| Secret | Descrição |
|--------|-----------|
| `SIENGE_TENANT` | Subdomínio do Sienge (ex: `riosset`) |
| `SIENGE_USER` | Usuário de API do Sienge |
| `SIENGE_PASS` | Senha de API do Sienge |
| `SIENGE_EMPRESA_ID` | ID da empresa no Sienge (padrão: `16`) |
| `GOOGLE_API_KEY` | Chave da API do Google Gemini |

### 2. GitHub Pages
Em **Settings → Pages**, selecione **Source: GitHub Actions**.

---

## Agendamento
O relatório é gerado automaticamente toda **segunda-feira às 7h (Brasília)**.

Para gerar manualmente: **Actions → Gerar Relatório de Inadimplência → Run workflow**.

---

## Migrar para Claude (quando quiser)

1. Adicione o secret `ANTHROPIC_API_KEY` no repositório
2. Em `scripts/gerar_relatorio.py`:
   - Comente a linha `GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]`
   - Descomente a linha `ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]`
   - Na função `chamar_llm()`, comente o bloco Google e descomente o bloco Anthropic
3. Em `.github/workflows/relatorio.yml`:
   - Comente a linha `GOOGLE_API_KEY: ...`
   - Descomente a linha `ANTHROPIC_API_KEY: ...`

---

## Estrutura do projeto
```
click/
├── .github/workflows/
│   └── relatorio.yml          # agendamento e publicação
├── docs/
│   ├── index.html             # página de navegação com histórico
│   ├── relatorios.json        # índice de relatórios disponíveis
│   └── relatorios/
│       ├── 2026-05-22.html
│       └── ...
└── scripts/
    ├── gerar_relatorio.py     # coleta Sienge + geração via LLM
    └── requirements.txt
```
