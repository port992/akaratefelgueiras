# Infraestrutura AKF (OpenTofu)

A infraestrutura associada à Associação de Karaté de Felgueiras fica versionada
junto da aplicação, mas não faz parte dos ficheiros publicados no GitHub Pages.
O ambiente de produção está em `environments/production/`. Usamos a linguagem
HCL (Terraform/OpenTofu), com o executor OpenTofu 1.13.2, por consistência com
a infraestrutura da Port992 e pelo suporte nativo à encriptação de estado.

## Fase 1 — inventário, sem provisionamento

Esta primeira configuração contém apenas data sources e outputs: lê os dados
existentes do GitHub e valida o domínio e a modalidade de publicação de Pages.
**Não contém recursos geridos, imports, criação de recursos nem alterações
a DNS, e-mail, GitHub Pages ou serviços cloud. Não executar `tofu apply`.**

| Elemento | Estado atual | Estratégia |
| --- | --- | --- |
| Repositório `port992/akaratefelgueiras`, público, branch `main` | Confirmado no GitHub | Inventário com `data.github_repository` |
| Hosting `akaratefelgueiras.pt` | GitHub Pages, GitHub Actions (workflow existente) | Inventário com `data.github_repository_pages`; configuração gerida só depois de inventariar e importar |
| CI/CD da aplicação | `.github/workflows/main.yml`, .NET 10, deployment de `release/wwwroot` | Manter workflow existente |
| DNS e registo do domínio | Fornecedores não confirmados nesta fase | Identificar fornecedor e registos, depois avaliar importação com o provider adequado |
| NGINX / Docker | Desenvolvimento e teste local, não hosting público | Manter fora da infraestrutura de produção |
| Formulário de contacto, cooldown de 72h | Planeado | Blazor WebAssembly, cooldown local após envio confirmado |
| Verifalia | Planeado | Browser App restrita ou credencial privada server-side; inventariar e documentar configuração do fornecedor |
| Envio EmailJS ou Brevo | Fornecedor por decidir | Configuração externa documentada até confirmar mecanismo de gestão fiável |
| Cloudflare Worker / Turnstile | Evolução planeada | Introduzir provider Cloudflare e recursos apenas quando a arquitetura for aprovada |
| CMS / autenticação / Headless Shopify | Futuro | Não criar nesta fase |

Não assumir que a zona DNS de `akaratefelgueiras.pt` pertence ao mesmo
fornecedor ou conta que `port992.net`. Inventariar antes de importar.
Não declarar providers sem recursos/consultas concretas, nem simular uma
integração externa com chamadas imperativas feitas por Terraform. As decisões
e os passos manuais ficam documentados até existir um provider ou API adequado.

## Preparação local (apenas leitura)

Requisitos: OpenTofu 1.13.2 (ver `.opentofu-version`), 1Password CLI se for
utilizado para disponibilizar os valores, e acesso de leitura ao repositório.
O provider GitHub está fixado em 6.13.0. Usar um token dedicado de privilégio
mínimo para este repositório (Metadata: read, Pages: read); o GitHub também
permite leitura anónima para recursos públicos, sujeito a limites de API.

1. Criar uma passphrase aleatória e exclusiva da AKF, de pelo menos 32 caracteres,
   e guardá-la em 1Password. Não reutilizar a chave de estado da Port992.
2. Copiar `.env.example` para `.env.op` dentro de
   `environments/production/` e ajustar as referências 1Password para os itens
   reais. O exemplo não contém valores nem exige que exista um cofre específico.
3. Executar:

```bash
cd infrastructure/environments/production
op run --env-file=.env.op -- tofu init -backend=false -lockfile=readonly
tofu fmt -check -recursive
op run --env-file=.env.op -- tofu validate
op run --env-file=.env.op -- tofu plan -input=false
```

O plano lê a configuração atual e apresenta `production_inventory`. É
normal aparecer uma diferença de outputs sem alterações de infraestrutura
quando não existe estado. Não guardar nem aplicar o plano nesta fase.
Se o tipo de publicação ou o domínio diferirem do esperado, parar e investigar;
não corrigir automaticamente nem mudar DNS/Pages.

## Estado, planos e segredos

- Encriptação nativa OpenTofu de estado e planos: PBKDF2 + AES-GCM, obrigatória
  e sem fallback para plaintext. A configuração requer OpenTofu, não a CLI
  HashiCorp Terraform.
- A passphrase é passada por `TF_VAR_state_encryption_passphrase`; não existe
  valor predefinido. Preservá-la no gestor de segredos — perder a chave pode
  significar perder o acesso ao estado/planos encriptados.
- O token GitHub é passado por `GITHUB_TOKEN`, não em HCL, tfvars ou outputs.
- Enquanto esta raiz é apenas de inventário, não precisa de backend remoto.
  Antes de importar recursos geridos, acordar backend privado, locking, backup
  e recuperação da chave de encriptação. Estado local, planos, caches e
  ficheiros de credenciais são ignorados por Git. Versionar o lock file.
- No futuro, guardar as credenciais privadas de Verifalia/Brevo no secret
  store do ambiente server-side; nunca em `wwwroot`, appsettings publicados
  ou parâmetros de build do WebAssembly. `sensitive = true` por si só não
  impede que um valor esteja no estado.
- O cooldown de 72h no browser é uma regra de experiência de utilização;
  quando for necessário impor um limite robusto, aplicar também rate limiting
  e verificação anti-abuso no endpoint server-side. O formulário público não
  deve depender de credenciais privadas no navegador.

## CI e adoção futura

O workflow `.github/workflows/infrastructure.yml` valida formatação, instalação
de providers e configuração. Num PR originado no próprio repositório ou numa
execução manual em `main`, o plano de inventário utiliza exclusivamente o
token temporário do GitHub Actions com permissões de leitura. Não recebe
segredos de produção e não executa apply. Utiliza uma passphrase efémera
apenas para a sessão CI, sem publicar qualquer plano/estado.

A publicação do sítio continua no GitHub Pages pelo workflow existente.
Antes de gerir um recurso existente, criar um PR separado, confirmar o
fornecedor e as permissões, preparar o backend, importar o recurso e rever
o plano até obter ausência de alterações inesperadas. Nenhuma adoção de
recursos é implícita nesta fase.

## Referências

- [OpenTofu: encriptação de estado e planos](https://opentofu.org/docs/language/state/encryption/)
- [Provider GitHub](https://search.opentofu.org/provider/integrations/github/)
- [GitHub Pages data source](https://registry.terraform.io/providers/integrations/github/6.13.0/docs/data-sources/repository_pages)
- [Permissões da API GitHub Pages](https://docs.github.com/en/rest/pages/pages#get-a-github-pages-site)
- [Verifalia: Browser Apps](https://verifalia.com/help/sub-accounts/how-to-manage-browser-apps)
- [Cloudflare: gestão de Turnstile através de Terraform](https://developers.cloudflare.com/turnstile/get-started/widget-management/terraform/)
