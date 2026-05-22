import os
import json
import base64
import requests
from datetime import date, datetime

# ── Configuração ──────────────────────────────────────────────────────────────
# Para trocar para Claude: renomeie GOOGLE_API_KEY para ANTHROPIC_API_KEY
# e ajuste a função chamar_llm() conforme comentários internos.

SIENGE_TENANT   = os.environ["SIENGE_TENANT"]      # ex: riosset
SIENGE_USER     = os.environ["SIENGE_USER"]
SIENGE_PASS     = os.environ["SIENGE_PASS"]
GOOGLE_API_KEY  = os.environ["GOOGLE_API_KEY"]
# ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]  # ← descomentar ao migrar

EMPRESA_ID      = os.environ.get("SIENGE_EMPRESA_ID", "16")
DATA_HOJE       = date.today().isoformat()          # ex: 2026-05-22

SIENGE_BASE     = f"https://api.sienge.com.br/{SIENGE_TENANT}/public/api/v1"
SIENGE_BULK     = f"https://api.sienge.com.br/{SIENGE_TENANT}/public/api/bulk-data/v1"

DOCS_DIR        = os.path.join(os.path.dirname(__file__), "..", "docs")
REL_DIR         = os.path.join(DOCS_DIR, "relatorios")
os.makedirs(REL_DIR, exist_ok=True)


# ── Autenticação Sienge ───────────────────────────────────────────────────────
def sienge_headers():
    cred = base64.b64encode(f"{SIENGE_USER}:{SIENGE_PASS}".encode()).decode()
    return {"Authorization": f"Basic {cred}", "Content-Type": "application/json"}


# ── Coleta de dados ───────────────────────────────────────────────────────────
def coletar_inadimplencia():
    """
    Busca parcelas em atraso via Bulk Data de Contas a Receber.
    Endpoint: GET /bulk-data/v1/receivable-bills/installments
    Parâmetros de filtro: companyId, situation (OVERDUE), startDueDate/endDueDate
    """
    url = f"{SIENGE_BULK}/receivable-bills/installments"
    params = {
        "companyId": EMPRESA_ID,
        "situation": "OVERDUE",        # apenas parcelas em atraso
        "startDueDate": "2020-01-01",  # histórico completo
        "endDueDate": DATA_HOJE,
    }
    parcelas = []
    offset = 0
    limit  = 200

    while True:
        params["offset"] = offset
        params["limit"]  = limit
        resp = requests.get(url, headers=sienge_headers(), params=params, timeout=30)
        resp.raise_for_status()
        body = resp.json()
        items = body.get("data", body.get("results", []))
        parcelas.extend(items)
        total = body.get("resultSetMetadata", {}).get("count", len(items))
        offset += limit
        if offset >= total:
            break

    return parcelas


def coletar_empreendimentos():
    """
    Busca nome dos empreendimentos (centros de custo) para enriquecer o relatório.
    Endpoint: GET /cost-centers
    """
    url = f"{SIENGE_BASE}/cost-centers"
    params = {"companyId": EMPRESA_ID, "limit": 200, "offset": 0}
    resp = requests.get(url, headers=sienge_headers(), params=params, timeout=30)
    resp.raise_for_status()
    items = resp.json().get("data", resp.json().get("results", []))
    return {str(i.get("id")): i.get("name", "") for i in items}


# ── Chamada à LLM ─────────────────────────────────────────────────────────────
def chamar_llm(prompt: str) -> str:
    """
    Atualmente usa Google Gemini (gratuito).
    Para migrar para Claude, comente o bloco Google e descomente o bloco Anthropic.
    """

    # ── Google Gemini ──────────────────────────────────────────────────────────
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={GOOGLE_API_KEY}"
    )
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    resp = requests.post(url, json=body, timeout=120)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]

    # ── Anthropic Claude (descomentar para migrar) ────────────────────────────
    # url = "https://api.anthropic.com/v1/messages"
    # headers = {
    #     "x-api-key": ANTHROPIC_API_KEY,
    #     "anthropic-version": "2023-06-01",
    #     "content-type": "application/json",
    # }
    # body = {
    #     "model": "claude-sonnet-4-20250514",
    #     "max_tokens": 8192,
    #     "messages": [{"role": "user", "content": prompt}],
    # }
    # resp = requests.post(url, headers=headers, json=body, timeout=120)
    # resp.raise_for_status()
    # return resp.json()["content"][0]["text"]


# ── Prompt de geração do relatório ────────────────────────────────────────────
PROMPT_TEMPLATE = """
Você é um analista financeiro especializado em carteiras de recebíveis de construtoras.
Receberá dados brutos de inadimplência no formato JSON e deverá gerar um relatório
completo em HTML, pronto para publicação.

DATA DO RELATÓRIO: {data}
EMPRESA: Riosset Engenharia LTDA

DADOS JSON:
{dados_json}

INSTRUÇÕES:
1. Calcule o aging por faixas: até 30d, 31-60d, 61-90d, 91-120d, 121-150d, 151-180d, +180d
2. Agrupe por empreendimento (campo costCenterId + costCenterName)
3. Monte a curva ABC: classe A = até 80% acumulado, B = 80-95%, C = 95-100%
4. Identifique os 3 principais alertas (concentração, risco de prescrição, contratos críticos)
5. Calcule: total inadimplente, total de parcelas, empreendimentos afetados
6. Para a taxa de inadimplência, use APENAS: valor em atraso / (valor em atraso + valor a vencer)
   se o campo de valor a vencer estiver disponível. Caso contrário, omita essa métrica.

FORMATO DE SAÍDA:
Retorne APENAS o código HTML completo, sem nenhum texto antes ou depois.
Sem markdown, sem ```html, apenas o HTML puro começando com <!DOCTYPE html>.

O HTML deve seguir exatamente este estilo visual:
- Fonte: DM Sans + DM Mono (Google Fonts)
- Paleta: fundo #F7F6F3, superfície branca, vermelho #C0392B para alertas críticos,
  âmbar #BA7517 para atenção, verde #2D6A3F para situação ok
- Cards de métricas com borda superior colorida
- Tabela ABC com badges coloridos por classe
- Gráficos usando Chart.js (CDN cdnjs.cloudflare.com)
- Rodapé com data de geração
- Totalmente responsivo
- Deve incluir no <head>: <meta name="relatorio-data" content="{data}">
"""


# ── Geração e salvamento ──────────────────────────────────────────────────────
def gerar_e_salvar():
    print(f"[{DATA_HOJE}] Coletando dados do Sienge...")
    try:
        parcelas       = coletar_inadimplencia()
        empreendimentos = coletar_empreendimentos()
    except Exception as e:
        print(f"Erro ao coletar dados: {e}")
        raise

    # Enriquece parcelas com nome do empreendimento
    for p in parcelas:
        cid = str(p.get("costCenterId", ""))
        p["costCenterName"] = empreendimentos.get(cid, f"Empreendimento {cid}")

    dados_json = json.dumps(parcelas, ensure_ascii=False, indent=2)
    print(f"  {len(parcelas)} parcelas coletadas.")

    print("Gerando relatório via LLM...")
    prompt = PROMPT_TEMPLATE.format(data=DATA_HOJE, dados_json=dados_json)
    html   = chamar_llm(prompt)

    # Remove possível markdown residual
    html = html.strip()
    if html.startswith("```"):
        html = html.split("\n", 1)[1]
        html = html.rsplit("```", 1)[0]

    # Salva relatório do dia
    arquivo_dia = os.path.join(REL_DIR, f"{DATA_HOJE}.html")
    with open(arquivo_dia, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Salvo: {arquivo_dia}")

    # Atualiza index.json com a lista de relatórios disponíveis
    index_path = os.path.join(DOCS_DIR, "relatorios.json")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            index = json.load(f)
    else:
        index = {"relatorios": []}

    datas_existentes = [r["data"] for r in index["relatorios"]]
    if DATA_HOJE not in datas_existentes:
        index["relatorios"].insert(0, {
            "data": DATA_HOJE,
            "label": datetime.strptime(DATA_HOJE, "%Y-%m-%d").strftime("%d/%m/%Y"),
            "parcelas": len(parcelas),
        })
        index["relatorios"].sort(key=lambda x: x["data"], reverse=True)

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    print(f"  index.json atualizado.")

    return arquivo_dia


if __name__ == "__main__":
    gerar_e_salvar()
    print("Concluído.")
