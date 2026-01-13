## Monetização (Instagram, TikTok e X) — Dinheiro do povo

Este documento consolida ideias de monetização **alinhadas com a missão** do projeto: transparência e auditoria pública, sem acusações.

Objetivo: criar um caminho sustentável para manter infra (AWS/Aura), melhorar produto e escalar a produção de conteúdo.

---

## Próximos passos (site): Apoie + Ads

### 1) Página “Apoie” + Pix (já implementável no MVP)

Objetivo: ter um CTA claro no site para financiar infra e desenvolvimento.

- **Página**: `/apoie`
- **Pix (chave)**: `dinheirodopovobrasil@gmail.com`
- **Conteúdo recomendado**:
  - 1–2 frases sobre missão e custos (AWS/Aura)
  - “Como seu apoio é usado” (infra, ingestão, melhorias)
  - botão “Copiar” para a chave

> Importante: nunca mostrar dados pessoais de doadores no site.

### 2) Ads no site (visualização + clique): estudo e estrutura

Objetivo: adicionar uma fonte recorrente de receita **sem prejudicar credibilidade** e **sem poluir a UI**.

#### Opção A (mais simples): Ads via rede (ex.: AdSense)

- **Prós**: implementação rápida, cobrança por CPM/CPC.
- **Contras**: requisitos/editorial, políticas, e necessidade de avisos/consentimento dependendo do tracking.

**Passos**
- Definir placements (ex.: 1 banner discreto no rodapé e/ou entre cards na Home).
- Criar página “Política de Privacidade” e “Cookies” (se usar ads personalizados/trackers).
- Integrar script do provedor e componentes de slot.

#### Opção B (controle maior): patrocínios diretos (banner fixo)

- **Prós**: controle editorial, previsível, sem trackers terceiros.
- **Contras**: exige vender/operar comercialmente.

**Passos**
- Definir pacote (rodapé/header, duração, relatório simples).
- Renderizar banners via config (JSON/env) + logs internos (views/clicks).

#### Medição de “visualização” e “clique” (sem invadir privacidade)

**Views (impressões)**
- Contar por slot (ex.: `home_footer_banner`) usando `IntersectionObserver` no frontend.
- Enviar evento agregado para o backend (ex.: batched) ou armazenar apenas em analytics do provedor.

**Clicks**
- Usar link intermediário (redirect) no backend para contar cliques sem expor URLs internas:
  - `GET /ads/click?id=<campaign_id>` → registra clique → `302` para destino.

> Recomendo começar com **métricas agregadas** (por dia/campanha) e sem armazenar IP/UA; se precisar, usar hashing + retenção curta e documentada (LGPD).

#### Checklist (para publicar com segurança)

- [ ] Ads não podem parecer “conteúdo editorial” (sempre sinalizar “Patrocinado/Anúncio”).
- [ ] UI: no máximo 1–2 placements por página, sem popups.
- [ ] Performance: lazy-load do script/slot, evitar bloquear render.
- [ ] LGPD: política clara + opção de consentimento se houver trackers/cookies.

---

## Princípios (para manter credibilidade)

- **Auditabilidade primeiro**: todo post deve ter um caminho claro de verificação (links para dashboards e, quando possível, `url_documento`).
- **Sem acusação**: indicadores quantitativos ≠ conclusão de fraude.
- **Metodologia simples**: explicar em 1–2 frases “o que o ranking mede” e o período.
- **Transparência do projeto**: custos (infra) + como a receita é usada (roadmap).

---

## Estratégia por rede

### Instagram (principal: alcance + confiança)

**Formatos**
- **Carrossel (6–8 slides)**: Top 10 do ano/mês; Top fornecedores; “Audite comigo”.
- **Reels (20–35s)**: resumo do carrossel + CTA para auditoria.
- **Stories**: enquetes (“qual tema amanhã?”), bastidores, metas.

**Template de carrossel (Top 10)**
- Slide 1: título forte + período (ex.: “Top 10 gastos — 2025”)
- Slide 2: metodologia curta (“dados oficiais + auditável no site”)
- Slides 3–6: ranking (2–3 nomes por slide; valor em destaque)
- Slide 7: como auditar (site → fornecedor/tipo → abrir documento)
- Slide 8: CTA (apoie) + disclaimer

**Monetização**
- **Doação recorrente** (Apoia.se/Patreon etc.) via link na bio.
- **Patrocínio institucional** de séries (com governança: patrocinador não escolhe pauta).
- **PRO (futuro)**: alertas/exports/API para uso profissional.

---

### TikTok (principal: descoberta)

**Formatos**
- **Vídeo curto 15–25s** com 1 insight por post (“Top 3”).
- **Série “Audite comigo”**: mostrar 1 clique no site + abrir `url_documento` (quando houver).

**Roteiro (15–25s)**
- Hook (0–2s): “Você sabia que…”
- Dado (2–10s): 1 número + 1 nome + período
- Prova (10–18s): “dá pra abrir o comprovante”
- CTA (18–25s): “link no perfil” / “comenta ‘2024’”

**Monetização**
- **Apoio recorrente** + metas públicas (crowdfunding por feature).
- Parcerias pontuais com organizações (sem interferência editorial).

---

### X (principal: viralidade + thread auditável)

**Formatos**
- **Thread** Top 10 com links “Como auditar”.
- Post único “Top 3” + link para dashboard.

**Template de thread (Top 10)**
- Tweet 1: título + 1 KPI global do período
- Tweets 2–11: posições 1–10 (um por tweet)
- Último: “Como auditar” + 3–10 links + disclaimer + CTA apoio

**Monetização**
- Assinaturas (se disponível na conta)
- Parcerias com veículos/coletivos (republicação com crédito)
- PRO (futuro): leads para export/alertas

---

## Produtos de monetização (sem fechar o acesso público)

### 1) Apoio recorrente (público geral)
O que entregar:
- posts antecipados
- versão estendida (mais contexto + mais links)
- roadmap e prestação de contas

### 2) PRO (jornalistas/ONGs/analistas)
Boas features “pagas” sem ferir missão:
- export CSV em massa
- alertas (email/Slack) por fornecedor/UF/tipo
- relatórios programados (top 10 mensal automático)
- limites maiores de API

### 3) Patrocínio (com governança)
Regras sugeridas:
- patrocinador nunca escolhe pauta
- transparência de valores e período do patrocínio
- posts patrocinados sempre sinalizados

---

## Calendário editorial simples (para começar)

- **3x/semana**: Top 10 (ano/mês)
- **2x/semana**: “Audite comigo” (1 fornecedor ou 1 tipo + 1–3 comprovantes)
- **1x/semana**: resumo da semana + CTA apoio

---

## CTA e “disclaimer” (texto padrão)

CTA sugerido:
- “Audite você mesmo: abra o dashboard e clique em fornecedor/tipo para ver despesas e comprovantes.”

Disclaimer sugerido:
- “Indicador quantitativo baseado em dados públicos oficiais. Não é acusação.”


