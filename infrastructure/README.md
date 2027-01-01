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

## Fase 2 — preview em Workers Static Assets

A migração é paralela: GitHub Pages permanece a origem de produção e o
Worker `akaratefelgueiras-preview` só é criado/atualizado por um dispatch
manual do workflow **Cloudflare preview** em `main`. Não é necessário
adicionar a zona à Cloudflare nem alterar nameservers na Amen.pt nesta fase.

- `deployment/cloudflare/wrangler.json` é a configuração versionada de
  publicação. Wrangler gere a versão do Worker e os assets, não OpenTofu.
  Não existe código server-side, ligação a CMS, rota personalizada ou domínio
  de produção. Só é publicado `release/wwwroot`.
- `environments/cloudflare-preview/` é uma raiz OpenTofu independente que
  inventaria a existência do Worker (Cloudflare provider 5.29.0). Continua
  apenas de leitura; não declarar um recurso `cloudflare_workers_script`
  concorrente com Wrangler. O plano pode ser executado antes do primeiro
  deployment e indicar `exists = false`. Não executar apply.
- GitHub Actions valida o build e os limites de Free (20 000 ficheiros,
  25 MiB por ficheiro), instala Wrangler a partir do lock file (com override temporário de `ws`
  para 8.23.4, corrigindo as vulnerabilidades da dependência transitiva;
  rever quando Miniflare atualizar a sua versão) e executa
  um dry-run sem token em cada PR. Não publica nem lê Cloudflare em PR.
- O preview tem `X-Robots-Tag: noindex, nofollow`, adicionado unicamente ao
  build Cloudflare. É público para avaliação, não um ambiente privado.
  O código de analytics continua igual ao site de produção; as visitas de
  teste podem aparecer nos dados. Não usar para recolher contactos reais.

### Preparação e primeira publicação

1. Confirmar que existe o subdomínio `workers.dev` na conta Cloudflare.
2. Criar/configurar o environment GitHub `cloudflare-preview` com
   a variável `CLOUDFLARE_ACCOUNT_ID` e o secret
   `CLOUDFLARE_API_TOKEN` (Workers Scripts Edit, Account Settings Read;
   só a conta pretendida, sem DNS). Não colocar token em variáveis ou
   no código. Restringir as branches permitidas do environment a `main`.
3. Depois do merge, selecionar **Actions → Cloudflare preview → Run
   workflow**, branch `main`. Manter `compare_performance` ativo para
   obter os quatro relatórios Lighthouse (mobile/desktop, nos dois
   endpoints). O URL real aparece no summary após publicação; a
   verificação HTTP testa HTML, fallback SPA, WASM e PDF, e noindex.
4. Rever o artefacto `cloudflare-hosting-performance`; as medições públicas
   são influenciadas pela rede e não são uma garantia de melhoria.
   Se a comparação falhar, o preview não altera o site de produção.
5. Só depois de aprovação explícita tratar da zona DNS, copiar todos os
   registos (incluindo e-mail), validar DNSSEC e associar o domínio.
   Num PR posterior adaptar o inventário e o workflow Pages antes de o
   desativar. Não alterar DNS neste PR.

### Inventário local do preview (apenas leitura)

Criar um token local separado, com Workers Scripts Read e Account Settings
Read, e guardá-lo no 1Password. A chave de encriptação do estado deve ser
independente da produção. Copiar `.env.example` para `.env.op` e substituir
os valores de exemplo, sem versionar o ficheiro.

```bash
cd infrastructure/environments/cloudflare-preview
op run --env-file=.env.op -- tofu init -backend=false -lockfile=readonly
op run --env-file=.env.op -- tofu validate
op run --env-file=.env.op -- tofu plan -input=false
```

[Documentação Workers Static Assets](https://developers.cloudflare.com/workers/static-assets/)
· [GitHub Actions](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/)
· [Limites](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/).

## Fase 3 — preparação da zona DNS

O [ambiente Cloudflare DNS](environments/cloudflare-dns/README.md) prepara a
zona pendente por OpenTofu, sem alterar a delegação DNS, os registos da
Amen.pt nem o alojamento de produção. O workflow também recolhe uma amostra
pública dos registos conhecidos (não substitui a exportação da zona).
**Confirmar e salvaguardar os serviços associados na Amen.pt antes de
qualquer alteração de nameservers.**


## Contacto — fase de interface

O componente de contacto permite preparar localmente um rascunho
`mailto:` para `akfelgueiras@gmail.com`. O utilizador confirma o envio na
sua aplicação de e-mail; não é feita qualquer chamada de envio ou
validação externa pelo site e os conteúdos não são persistidos pela
aplicação. O formulário continua utilizável em GitHub Pages ou na
versão estática Cloudflare.

A integração posterior substituirá a preparação do rascunho pelo envio
através de um endpoint privado quanto às credenciais do fornecedor
(Worker público protegido contra abuso). Validar os dados e Verifalia
server-side, verificar Turnstile, tratar o envio e retornar sucesso
apenas quando o fornecedor aceitar a mensagem. Aplicar o cooldown de
72h no browser apenas após essa resposta, com proteção independente no
servidor. Não guardar conteúdo pessoal em `localStorage`, em logs ou
em estado OpenTofu. Nenhuma alteração de DNS ou novo segredo é necessário
para a fase de interface.
