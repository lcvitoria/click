name: Gerar Relatório de Inadimplência

on:
  # Agendamento automático — toda segunda-feira às 7h (horário de Brasília = 10h UTC)
  schedule:
    - cron: "0 10 * * 1"

  # Permite disparar manualmente pela interface do GitHub (aba Actions → Run workflow)
  workflow_dispatch:

permissions:
  contents: write
  pages: write
  id-token: write

jobs:
  gerar-relatorio:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout do repositório
        uses: actions/checkout@v4
        with:
          token: ${{ secrets.GITHUB_TOKEN }}

      - name: Configurar Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Instalar dependências
        run: pip install requests

      - name: Executar script de geração
        env:
          SIENGE_TENANT:    ${{ secrets.SIENGE_TENANT }}
          SIENGE_USER:      ${{ secrets.SIENGE_USER }}
          SIENGE_PASS:      ${{ secrets.SIENGE_PASS }}
          SIENGE_EMPRESA_ID: ${{ secrets.SIENGE_EMPRESA_ID }}
          GOOGLE_API_KEY:   ${{ secrets.GOOGLE_API_KEY }}
          # ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}  # ← descomentar ao migrar
        run: python scripts/gerar_relatorio.py

      - name: Commit e push dos relatórios gerados
        run: |
          git config user.name  "github-actions[bot]"
          git config user.email "github-actions[bot]@users.noreply.github.com"
          git add docs/
          git diff --staged --quiet || git commit -m "relatório: $(date +'%Y-%m-%d')"
          git push

  publicar-pages:
    needs: gerar-relatorio
    runs-on: ubuntu-latest

    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}

    steps:
      - name: Checkout do repositório
        uses: actions/checkout@v4
        with:
          ref: main

      - name: Configurar GitHub Pages
        uses: actions/configure-pages@v5

      - name: Upload dos arquivos para Pages
        uses: actions/upload-pages-artifact@v3
        with:
          path: docs/

      - name: Publicar no GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
