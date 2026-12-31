# akaratefelgueiras
Página web da Associação de Karaté de Felgueiras

## Exportação de horários

O botão de descarga gera um PDF A4 horizontal no navegador, a partir de uma fotografia dos
horários filtrados por localidade e modalidade. A grelha apresenta os dias nas
colunas, os espaços de treino nas linhas e cada sessão na célula correspondente. Não requer um backend, uma
janela de impressão, uma API paga ou um PDF estático.

- `Components/Home/TrainingScheduleContent.cs`: fonte única dos dados.
- `Components/Home/TrainingSchedulePdfHtml.cs`: HTML autónomo e CSS de impressão.
- `src/Pdf.Abstractions` e `src/Pdf.Peach`: contrato e adaptador PeachPDF
  0.10.2 reutilizados do projeto curriculum-vitae.
- `Services/BrowserPdfConverter.cs`: carrega o motor e as fontes locais apenas
  quando é pedida a exportação; o JS apenas descarrega os bytes gerados em C#.
- Ao atualizar o motor, sincronizar as entradas `BlazorWebAssemblyLazyLoad`
  do csproj com a lista de assemblies do serviço e validar o arranque e a descarga.
- As fontes Liberation Sans WOFF e os avisos de licença acompanham o site em
  `wwwroot/fonts/` e `wwwroot/licenses/`.

A conversão é feita no browser e pode bloquear brevemente a interface durante
a composição do PDF. Não são incluídos mapas nem chamadas a fontes externas.
Os testes de CI abrem o site publicado, validam as combinações dos filtros,
descarregam PDFs e inspecionam o texto com Poppler.

## Infraestrutura

O inventário e a configuração de Infrastructure as Code (OpenTofu) estão em
[`infrastructure/`](infrastructure/README.md). A primeira fase é apenas de
leitura, sem importação, provisionamento ou alterações ao GitHub Pages.

O [preview Cloudflare](infrastructure/README.md#fase-2--preview-em-workers-static-assets)
será publicado em paralelo com o GitHub Pages através de uma execução manual
do workflow **Cloudflare preview**; a configuração do domínio não se altera.
