## Terraform (AWS) — Deploy POC do Dinheiro do povo

Objetivo: subir um POC **público** na AWS com:
- **EC2** rodando Nginx (frontend + proxy `/api`) e FastAPI (somente localhost)
- **Neo4j no AuraDB** (fora da VPC)
- **Ingestão protegida** por `INGEST_API_KEY`
- **Domínio/HTTPS por último**

---

## Arquitetura (POC)

- Internet → **:80/:443** → **Nginx** (na EC2)
  - `GET /` → frontend (arquivos estáticos)
  - `GET /api/*` → proxy interno → `http://127.0.0.1:8000/*`
- FastAPI:
  - bind **apenas** em `127.0.0.1:8000`
- AuraDB:
  - conexão de saída da EC2 → Aura (porta bolt + TLS conforme Aura)

**Não expor** a porta 8000 publicamente é obrigatório.

---

## Estrutura recomendada no repo

Implementado no repo:

- `infra/terraform/`
  - `versions.tf`, `providers.tf`, `locals.tf`
  - `network.tf` (VPC/subnet/IGW/routes)
  - `security.tf` (SG 80/443 + SSH opcional)
  - `iam.tf` (role/profile SSM)
  - `compute.tf` (EC2 + user_data)
  - `user_data.sh` (bootstrap: nginx + proxy `/api` → 127.0.0.1:8000)
  - `variables.tf`, `outputs.tf`
  - `README.md`

---

## 1) Terraform — recursos mínimos (checklist)

### Networking
- VPC
- 1 subnet pública
- Internet Gateway
- Route table + route `0.0.0.0/0 → IGW`

### Security Group (EC2)
Inbound:
- `80` (0.0.0.0/0)
- `443` (0.0.0.0/0) — pode deixar preparado mesmo antes do domínio
- (opcional) `22` somente seu IP (ou não abrir e usar SSM)

Outbound:
- `0.0.0.0/0` (para alcançar Aura e APIs públicas)

### IAM/SSM
Criar IAM role e instance profile com:
- `AmazonSSMManagedInstanceCore`

### EC2
- Ubuntu 22.04 LTS
- `t3.small` ou `t3.micro` (POC)
- 20–30GB gp3
- Tagging completo

---

## 2) Variáveis (inputs)

Recomendadas:
- `aws_region`
- `project` (ex.: `dinheiro-do-povo`)
- `env` (ex.: `poc`)
- `owner` (email/username)
- `instance_type`
- `ssh_allowed_cidr` (opcional)
- `ssh_key_name` (opcional, para SSH)
- `artifacts_bucket_name` (opcional, 1 bucket S3 para front/back)
- `aura_neo4j_uri`, `aura_neo4j_user`, `aura_neo4j_password`
- `ingest_api_key`

**Importante**: não commitar segredos. Use `terraform.tfvars` local, SSM Parameter Store, ou GitHub Secrets.

Exemplo de `terraform.tfvars` (local, não commitar):

```hcl
aws_region        = "us-east-1"
project           = "dinheiro-do-povo"
env               = "poc"
owner             = "klaus@example.com"
instance_type     = "t3.small"
ssh_allowed_cidr  = "" # ou "SEU_IP/32"
ssh_key_name      = "" # nome do Key Pair na AWS (ex.: "dinheiro-do-povo")
artifacts_bucket_name = "" # opcional; vazio => Terraform cria um bucket único com prefixo

ingest_api_key      = "COLOQUE_UMA_CHAVE_FORTE"
aura_neo4j_uri       = "neo4j+s://xxxx.databases.neo4j.io"
aura_neo4j_user      = "neo4j"
aura_neo4j_password  = "COLOQUE_A_SENHA"
```

---

## 3) User data (bootstrap) — sugestão

No `user_data.sh`, instalar:
- `nginx`
- Python 3 + venv (ou Docker, se preferir)
- serviço `systemd` para rodar FastAPI em `127.0.0.1:8000`
- copiar/build do frontend para `/var/www/dinheiro-do-povo`
- configurar Nginx:
  - SPA fallback (`try_files $uri /index.html`)
  - proxy `/api/` → `127.0.0.1:8000`

**Obs**: Para POC, você pode manualmente “scp/build + ssh” depois. Terraform pode ficar só com infra.

---

## 4) State remoto (recomendado)

Para evitar perder state:
- S3 bucket para state
- DynamoDB table para lock

Isso geralmente é o “passo 0” (infra do Terraform).

---

## 5) Outputs úteis

- `public_ip`
- `instance_id`
- `ssh_command` (se usar SSH)
- `site_url` (ex.: `http://<ip>`)
- `artifacts_bucket` (bucket S3 para artifacts)
- `artifacts_frontend_prefix` / `artifacts_backend_prefix`

---

## 6) Checklist de segurança (POC público)

- [ ] SG não expõe `8000`
- [ ] FastAPI bind em `127.0.0.1:8000`
- [ ] Ingestão protegida por `INGEST_API_KEY` (header `X-Ingest-Key`)
- [ ] Credenciais Aura em env vars (não hard-coded)
- [ ] Acesso admin via SSM (sem SSH público), se possível
- [ ] Se usar SSH: `ssh_allowed_cidr = "SEU_IP/32"` e `ssh_key_name = "<key pair name>"`

---

## 7) Domínio/HTTPS (último passo)

Opção A (simples/POC):
- Let’s Encrypt (Certbot) no Nginx + DNS apontando para o IP

Opção B (mais “AWS padrão”, mais caro/complexo):
- ALB + ACM + target EC2

### Opção A (recomendado no POC): DNS + Certbot (Nginx)

**Objetivo**: servir o site em `https://dinheirodopovo.com.br` e expor a API **somente** via Nginx em:
- **produção**: `https://dinheirodopovo.com.br/api/*`

#### 1) DNS (domínio → EC2)

No seu provedor DNS (Registro.br / Cloudflare / Route53):
- Crie um **A record**:
  - **Nome**: (root) — no Route 53 deixe **em branco** ou use `dinheirodopovo.com.br` 
  - **Tipo**: `A`
  - **Valor**: `<PUBLIC_IP_DA_EC2>`
- Crie o **www**:
  - **Nome**: `www`
  - **Tipo**: `CNAME`
  - **Valor**: `dinheirodopovo.com.br` (ou um A record para o mesmo IP)

> Dica: se quiser estabilidade, use **Elastic IP** (EIP) para evitar trocar DNS quando recriar a instância.

#### 2) Ajustar o `server_name` do Nginx (na EC2)

Na EC2 (via SSH/SSM):

```bash
sudo sed -i 's/server_name _;/server_name dinheirodopovo.com.br www.dinheirodopovo.com.br;/' /etc/nginx/sites-available/dinheiro-do-povo
sudo nginx -t
sudo systemctl reload nginx
```

#### 3) Emitir certificado HTTPS (Let’s Encrypt)

Na EC2:

```bash
sudo apt-get update -y
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx \
  -d dinheirodopovo.com.br -d www.dinheirodopovo.com.br \
  -m dinheirodopovobrasil@gmail.com --agree-tos --non-interactive --redirect
```

#### 4) Testes (produção)

```bash
curl -I https://dinheirodopovo.com.br/
curl -I https://dinheirodopovo.com.br/api/health
```

#### 5) Renovação automática

No Ubuntu, o `certbot` costuma instalar timer de renovação. Verifique:

```bash
systemctl list-timers | grep -i certbot || true
```

---

Se você quiser, eu posso agora:
- criar a pasta `infra/terraform/` com o esqueleto dos `.tf` e variáveis, ou
- manter o Terraform só para infra e deixar o deploy (nginx/app) como passo manual (mais rápido para POC).

---

## Testando o deploy (passo a passo)

### Pré-requisitos (na sua máquina)
- Terraform >= 1.6
- AWS CLI configurado (`aws configure`) ou `AWS_PROFILE`
- Permissões AWS para criar VPC/EC2/SG/IAM/SSM
- Credenciais do AuraDB (URI/user/password)

### 1) Criar `terraform.tfvars` (local)
Crie em `infra/terraform/terraform.tfvars` (não commitar) com as variáveis do exemplo deste doc.

### 2) Rodar Terraform

```bash
cd infra/terraform
terraform init
terraform plan
terraform apply
```

Ao final, anote:
- `site_url` (HTTP) — deve abrir a página “Dinheiro do povo — POC”
- `instance_id` — para acessar via SSM
- (se usar SSH) `public_ip` — para `ssh ubuntu@<ip>`

### 3) Acessar a EC2 via SSH

```bash
ssh -i /caminho/para/sua-chave.pem ubuntu@<public_ip> 
ssh - /Users/klausmueller/Documents/GitHub/change-brazil-mvp/infra/terraform/key/dinheiro-do-povo.pem ubuntu@13.221.137.127
```

Pré-requisitos:
- no `terraform.tfvars`: `ssh_key_name = "<nome-do-keypair>"` e `ssh_allowed_cidr = "SEU_IP/32"`

### 4) Verificar Nginx

Na EC2:
- `sudo systemctl status nginx`
- `sudo nginx -t`

### 5) Deploy do frontend (manual no POC)

Faça build local:
- `cd frontend && npm run build`

Opção recomendada: **S3 (1 bucket) + SSM** (sem SSH público).

1) Crie um zip do build:

```bash
cd frontend
cd dist
zip -r ../dist.zip .
```

2) Envie para o bucket (no seu laptop/CI):

```bash
aws s3 cp dist.zip s3://dinheiro-do-povo-s3-bucket/frontend/dist.zip
```

3) Entre na instância via SSM e aplique:

```bash
 ssh -i "dinheiro-do-povo.pem" ubuntu@<ip>
```

Na EC2:

```bash
sudo mkdir -p /var/www/dinheiro-do-povo
aws s3 cp s3://dinheiro-do-povo-s3-bucket/frontend/dist.zip /tmp/dist.zip
sudo rm -rf /var/www/dinheiro-do-povo/*
sudo unzip -o /tmp/dist.zip -d /var/www/dinheiro-do-povo
sudo systemctl restart nginx
```

> Observação: o objetivo é que o zip tenha `index.html`, `assets/`, `img/` **na raiz** (sem criar `dist/` dentro de `/var/www/dinheiro-do-povo`). O comando acima já faz isso.

### 6) Subir o backend (manual no POC)

Rode o FastAPI em `127.0.0.1:8000` e configure env vars:
- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` (Aura)
- `INGEST_API_KEY`

Depois teste pelo Nginx:
- `curl http://localhost/api/health` (na EC2)

Opção recomendada: **S3 + SSM**.

1) Crie um zip do backend (no seu laptop/CI). Exemplo simples:

```bash
zip -r backend.zip src pyproject.toml requirements.txt
```

2) Envie para o bucket:

```bash
aws s3 cp backend.zip s3://dinheiro-do-povo-s3-bucket/backend/backend.zip
```

3) Via SSM, na EC2:

```bash
sudo mkdir -p /opt/dinheiro-do-povo/backend
aws s3 cp s3://dinheiro-do-povo-s3-bucket/backend/backend.zip /tmp/backend.zip
sudo rm -rf /opt/dinheiro-do-povo/backend/*
sudo unzip -o /tmp/backend.zip -d /opt/dinheiro-do-povo/backend
```

Depois, crie/atualize seu venv e rode o servidor bindando em localhost:

```bash
cd /opt/dinheiro-do-povo/backend
# Recomendado: o diretório deve pertencer ao usuário (evita venv/root e erros de permissão)
sudo chown -R ubuntu:ubuntu /opt/dinheiro-do-povo/backend

rm -rf .venv
python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/pip install -r requirements.txt
```

#### Rodar como serviço (systemd) — recomendado (continua após fechar o terminal)

1) Crie um arquivo de env (segredos ficam fora do unit):

```bash
sudo mkdir -p /etc/dinheiro-do-povo
sudo tee /etc/dinheiro-do-povo/backend.env >/dev/null <<'ENV'
NEO4J_URI=neo4j+s://xxxx.databases.neo4j.io
NEO4J_USER=neo4j
NEO4J_PASSWORD=COLOQUE_A_SENHA
INGEST_API_KEY=COLOQUE_UMA_CHAVE_FORTE
ENV
sudo chmod 600 /etc/dinheiro-do-povo/backend.env
```

2) Crie o unit do systemd:

```bash
sudo tee /etc/systemd/system/dinheiro-do-povo-api.service >/dev/null <<'UNIT'
[Unit]
Description=Dinheiro do povo API (FastAPI)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/opt/dinheiro-do-povo/backend
EnvironmentFile=/etc/dinheiro-do-povo/backend.env
Environment=PYTHONPATH=/opt/dinheiro-do-povo/backend/src
ExecStart=/opt/dinheiro-do-povo/backend/.venv/bin/python -m uvicorn change_brazil_mvp.api:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT
```

3) Suba e habilite no boot:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now dinheiro-do-povo-api
sudo systemctl status dinheiro-do-povo-api --no-pager
```

4) Logs:

```bash
sudo journalctl -u dinheiro-do-povo-api -f
```

5) Testes:

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS http://localhost/api/health
```

### (Opcional) Acesso por SSH usando Key Pair

1) Crie/tenha um **Key Pair** na AWS (EC2 → Key Pairs) na **mesma região** do deploy.
2) No `terraform.tfvars`, configure:
   - `ssh_key_name = "<nome-do-key-pair>"`
   - `ssh_allowed_cidr = "SEU_IP/32"` (senão a porta 22 nem abre)
3) Após `terraform apply`, conecte:

```bash
ssh -i /caminho/para/sua-chave.pem ubuntu@<public_ip>
```

**Nota**: alterar `ssh_key_name` depois geralmente força **recriar a instância** (novo `aws_instance`).


