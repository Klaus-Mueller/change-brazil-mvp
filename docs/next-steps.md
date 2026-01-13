## Próximos passos (deploy POC na AWS)

Decisões para o POC:
- **Neo4j**: será **AuraDB** (gerenciado)
- **Site**: **público**
- **Domínio/HTTPS**: será o **último passo**

---

### 1) Infra (Terraform)

Objetivo: subir uma EC2 que rode **backend + nginx** e sirva o frontend, com rede e segurança corretas.

- Criar **VPC + Subnet pública + Internet Gateway + Route Table**
- Criar **Security Group**:
  - liberar **80/443** para o público
  - (opcional) liberar **22** somente para seu IP, ou preferir **SSM** (sem SSH)
  - **não expor** `8000` (FastAPI) publicamente
- Criar **EC2** (Ubuntu 22.04) + **IAM Role** com `AmazonSSMManagedInstanceCore`
- Tags de custo (em tudo): `Project=dinheiro-do-povo`, `Env=poc`, `Owner=...`
- (recomendado) Backend de state: **S3 + DynamoDB lock**

**Detalhes completos**: ver `docs/terraform.md`.

---

### 2) Deploy da aplicação na EC2

- **Backend (FastAPI)** rodando em `127.0.0.1:8000` (porta não pública)
- **Nginx** servindo o frontend (Vite build) e proxyando `/api/*` para `127.0.0.1:8000`
- Configurar env vars do backend:
  - `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` (Aura)
  - `INGEST_API_KEY` (para proteger ingestão)

---

### 3) Operação inicial (sem domínio)

- Acessar via **IP público** da EC2 (HTTP)
- Confirmar:
  - UI abre
  - `/api/health` responde
  - ingestão funciona apenas com `X-Ingest-Key`

---

### 4) Domínio + HTTPS (último passo)

- Comprar domínio (Route53 ou outro)
- Apontar DNS para o IP/ALB (se usar)
- Habilitar HTTPS (Let’s Encrypt no Nginx ou ALB+ACM)