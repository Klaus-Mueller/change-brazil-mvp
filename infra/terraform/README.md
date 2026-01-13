## Terraform (AWS) — Infra POC

Esta pasta contém a infraestrutura mínima (POC) para rodar o **Dinheiro do povo** em uma EC2 com:
- Nginx (frontend + proxy `/api`)
- FastAPI (bind em `127.0.0.1:8000`, não exposto publicamente)
- Neo4j no AuraDB (externo)

### Como usar (alto nível)

1) Crie um arquivo local `terraform.tfvars` (não commitar) com suas variáveis.
2) Rode:

```bash
cd infra/terraform
terraform init
terraform plan
terraform apply
```

### Acesso recomendado

Este POC habilita **SSM** para acesso administrativo (sem SSH público), via IAM role `AmazonSSMManagedInstanceCore`.


