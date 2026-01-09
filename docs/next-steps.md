## Próximos passos (conteúdo gerado a partir do Neo4j)

Objetivo: gerar **posts em texto** (sem imagem por enquanto) com base em dados públicos já ingeridos no Neo4j, de forma **auditável** (com links para detalhamento e, quando possível, `url_documento`).

Decisões iniciais:
- **Formato inicial**: Top 10 (rápido e repetível)
- **Período inicial**: **2025** (único ano ingerido agora)
- **Output**: texto pronto para copiar/colar em redes sociais

---

## 1) Definir o “template” do post (sem IA primeiro)

Antes de LLM, deixe o formato determinístico para ser consistente e evitar “alucinação”.

Exemplo de template (Top 10 — 2025):

- **Título**: “Top 10 deputados que mais gastaram em 2025”
- **Corpo**:
  - “No ano de 2025, estes foram os 10 deputados com maior total de despesas registradas.”
  - Lista numerada com `nome (partido/uf) — R$ total`
- **Como auditar**:
  - “Abra o dashboard do deputado e clique em fornecedores/tipos para ver despesas e comprovantes (`url_documento`).”
  - Links diretos para a UI (por deputado): `/deputados/{id}?ano=2025`
- **Disclaimer** (sempre):
  - “Indicadores quantitativos baseados em dados públicos oficiais. Não é acusação.”

---

## 2) Reaproveitar o que já existe hoje (caminho mais rápido)

Hoje o sistema já tem:
- `GET /overview?ano=2025` → já retorna Top gastadores (ranking) e totais globais
- Páginas de auditoria:
  - Fornecedor: `/fornecedores/:id?...` (lista despesas + `url_documento`)
  - Tipo: `/deputados/:id/tipos/:tipo?...` (lista despesas + `url_documento`)

Ou seja, dá para publicar Top 10 **já** usando os dados do `/overview` + links de auditoria.

---

## 3) Criar um endpoint “gerador de post” (primeira versão, sem IA)

Adicionar no backend um endpoint que retorna o texto pronto:

- `GET /posts/top-deputies?ano=2025`

Resposta sugerida:
```json
{
  "title": "Top 10 deputados que mais gastaram em 2025",
  "text": "…texto final pronto…",
  "period": {"ano": 2025},
  "data": {
    "ranking": [{"deputy_id": 123, "nome": "...", "total": 12345.67}]
  },
  "sources": {
    "api": [{"endpoint": "/deputados/{id}/despesas", "params": {"ano": 2025}}],
    "ui_audit": ["/deputados/123?ano=2025"]
  }
}
```

Benefícios:
- você consegue gerar textos consistentes
- vira base para “IA escrever melhor” depois, sem mudar o pipeline de dados

---

## 4) Auditabilidade mais forte (fase 2, ainda rápida)

Para cada deputado do Top 10, anexar 1–3 despesas “auditáveis”:
- maior despesa do ano com `url_documento` disponível (se existir)
- incluir `fornecedor`, `data_documento`, `valor`, `url_documento`

Isso permite que o post tenha links reais de comprovantes.

---

## 5) Só depois: adicionar IA (LLM) como “camada editorial”

Quando o pipeline estiver sólido, a IA entra para:
- melhorar clareza/linguagem
- adaptar para diferentes redes (X/Instagram/Threads)
- manter um tom “popular e auditável”

Regra de ouro:
- a IA recebe **apenas JSON estruturado** (ranking + fontes + links)
- a IA não inventa números nem interpretações acusatórias

---

## 6) Operação (publicação)

Versão inicial:
- gerar texto → copiar/colar manualmente

Versão depois:
- “fila de drafts” (salvar JSON + texto + timestamp)
- revisão humana antes de publicar