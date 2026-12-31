# AKF — preparação da zona Cloudflare DNS

Esta raiz é independente de `production` e `cloudflare-preview`, e contém
apenas a futura zona completa `akaratefelgueiras.pt`. O provider está fixado
em 5.29.0, como no preview. O recurso `cloudflare_zone.akf` tem
`prevent_destroy` para reduzir o risco de eliminação acidental.

**Não executar apply nem alterar nameservers neste PR.** A criação de uma
zona Cloudflare é distinta da delegação no registrar. A criação só será
autorizada depois da revisão do plano e do inventário; a alteração da
delegação será uma fase posterior, separada. Não existem registos DNS,
rotas, custom domains, subscrições pagas nem configuração de DNSSEC nesta
raiz.

## 1. Inventário antes de qualquer alteração

- Confirmar na Amen.pt quais os serviços associados ao domínio: registo,
  alojamento, caixas de e-mail, aliases e encaminhamentos.
- **A Amen.pt alerta que alterar para DNS externos pode eliminar serviços
  associados ao domínio.** Se existirem, obter confirmação do fornecedor
  e realizar backups/exportação (incluindo conteúdos de mailbox), ou migrar
  esses serviços previamente.
- Em Amen.pt: Domínio & DNS → Configuração DNS → Gestão de DNS avançada.
  Exportar a zona se disponível; em alternativa, guardar a lista integral
  dos registos, com tipo, nome, conteúdo, TTL e prioridade. Guardar também
  nameservers anteriores e DS/DNSSEC do registrar.
- Comparar a origem com a consulta pública realizada pelo workflow de
  infraestrutura (`public-dns-snapshot`). A consulta de nomes conhecidos
  **não descobre todos os registos**, em particular selectors DKIM,
  validações de fornecedores, subdomínios e possíveis wildcards. Não
  declarar registos a partir do snapshot público sem confirmação.
- Guardar o inventário e backups localmente de forma privada; não
  versionar ficheiros de credenciais, planos ou estado.

Consulta complementar em Debian (sem credenciais):

```bash
python3 scripts/snapshot-akf-dns.py --output /tmp/akf-public-dns.json
```

## 2. Token e plano de preparação

O token de deployment Wrangler **não** gere zona/DNS.

Criar um token de bootstrap local temporário, dedicado à zona, com Zone
→ Zone → Edit (Zone Zone Edit), limitado à conta pretendida. Como a zona
ainda não existe, a política poderá ter de incluir todas as zonas dessa
conta. Usar validade curta e revogar/restringir o token assim que a zona
for criada. Não o adicionar ao GitHub. Em alternativa, se a zona já
existir na Cloudflare, usar um token restrito à zona e importá-la em vez
de criar outra. Acrescentar permissões DNS apenas no PR de gestão dos
registos.

Preparar o estado: a encriptação OpenTofu é obrigatória, com passphrase
independente das restantes raízes. Antes de gerir recursos, confirmar
se se utiliza backend privado/locking ou um único operador com estado
local encriptado e backup recuperável (incluindo a chave, gerida no
1Password). Não perder nem sobrescrever um estado existente.

Copiar `.env.example` para `.env.op`, preencher as referências e o
Account ID, e executar apenas:

```bash
cd infrastructure/environments/cloudflare-dns
op run --env-file=.env.op -- tofu init -lockfile=readonly
op run --env-file=.env.op -- tofu validate
op run --env-file=.env.op -- tofu plan -out=zone.tfplan -input=false
```

Rever o plano: quando a zona ainda não existir, só deverá apresentar
**1 recurso a adicionar, 0 a alterar, 0 a destruir**. Se a zona já
existir, confirmar ID e conta e importar o recurso antes de planear.
Não aplicar o plano sem aprovação separada; não alterar nameservers
automaticamente. Não versionar o plano encriptado nem o estado.

## 3. Fases posteriores (fora deste PR)

1. Criar/adotar a zona Cloudflare pendente após aprovação, confirmar
   plano Free, nameservers atribuídos, ID e status.
2. Criar/adotar declarativamente todos os registos válidos a partir do
   inventário Amen.pt confirmado (preservar mail, DKIM/SPF/DMARC,
   verificações, TTL e MX; manter DNS-only nos registos de mail).
3. Confirmar que os servidores atribuídos respondem com os registos
   esperados; manter **GitHub Pages** como origem inicial. Validar também
   plano de rollback, backups e política do registrar.
4. Apenas após aprovação explícita e confirmação de DS/DNSSEC,
   alterar a delegação no registrar. Confirmar a ativação e testar
   website/e-mail.
5. Associar o domínio de produção a uma versão de Worker sem headers
   de preview/noindex; verificar SSL, SEO, routing, e-mail e rollback.
   Só depois retirar o GitHub Pages.

## Documentação

- [Amen.pt — alterações de DNS e serviços](https://www.amen.pt/help/alteracao-de-dns/)
- [Amen.pt — configuração da zona DNS](https://www.amen.pt/assistencia/faq-dominios/dns/)
- [Cloudflare — criar zona](https://developers.cloudflare.com/api/zones/methods/create/)
- [Cloudflare — preparar os nameservers](https://developers.cloudflare.com/dns/zone-setups/full-setup/setup/)
- [Cloudflare — DNS quick scan](https://developers.cloudflare.com/dns/zone-setups/reference/dns-quick-scan/)
