using System.Runtime.CompilerServices;
using Microsoft.AspNetCore.Components.WebAssembly.Services;
using Port992.Pdf;
using Port992.Pdf.Peach;

namespace AKarateFelgueiras.Services;

/// <summary>Loads the optional renderer and same-origin fonts only when a PDF is requested.</summary>
public sealed class BrowserPdfConverter(HttpClient http, LazyAssemblyLoader loader) : IHtmlToPdfConverter
{
    // Keep in sync with the BlazorWebAssemblyLazyLoad items in the application project.
    private static readonly string[] RendererAssemblies =
    [
        "Pdf.Peach.wasm",
        "MimeKit.Core.wasm",
        "PeachBrackets.wasm",
        "PeachDrawing.wasm",
        "PeachDrawing.Core.wasm",
        "PeachDrawing.PDF.wasm",
        "PeachDrawing.Text.wasm",
        "PeachDrawing.Text.Data.wasm",
        "PeachImage.wasm",
        "PeachPDF.wasm",
        "System.Security.Cryptography.Pkcs.wasm",
    ];

    private bool rendererLoaded;
    private byte[][]? fonts;

    public async Task<byte[]> ConvertAsync(string html, CancellationToken cancellationToken = default)
    {
        if (!rendererLoaded)
        {
            await loader.LoadAssembliesAsync(RendererAssemblies);
            rendererLoaded = true;
        }

        fonts ??= await Task.WhenAll(
            http.GetByteArrayAsync("fonts/LiberationSans-Regular.woff", cancellationToken),
            http.GetByteArrayAsync("fonts/LiberationSans-Bold.woff", cancellationToken));

        return await RenderAsync(html, fonts, cancellationToken);
    }

    // Do not JIT the method referencing the lazy adapter before the assemblies are available.
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static Task<byte[]> RenderAsync(string html, byte[][] fonts, CancellationToken cancellationToken)
        => new PeachHtmlToPdfConverter(fonts, landscape: true).ConvertAsync(html, cancellationToken);
}
