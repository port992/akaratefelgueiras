# Homepage Hero slider

The Hero keeps its original title, AKF logo and art direction. The initial
production content contains **one photograph**; the slider only exposes
navigation when there are two or more slides.

## Content

`Components/Home/HeroSection.razor` owns the institutional heading,
logo and outer layout. `HeroSlider.razor` owns the photo, gradients,
CSS-isolated artwork and manual navigation. The `HeroSlide` record contains the
image path, Portuguese alternative text, intrinsic dimensions, and optional
responsive `srcset` / `sizes`. `HeroContent.Slides` is the current
code-managed source; the Hero also accepts an `IReadOnlyList<HeroSlide>`
parameter for a future content provider. An empty list uses the original
photo as a fallback.

To add a photo, add the licensed AKF asset under `wwwroot/akaratefelgueiras/`
and append a `HeroSlide` to `HeroContent.Slides`. Supply the real image
dimensions and a meaningful alt description. For wide photos, review the
existing Hero crop and text contrast at every breakpoint. Responsive
variants must show the same photo, and their `w` descriptors must match the
real file widths.

The first slide **must** match the responsive image preload in
`wwwroot/index.html`, including both `srcset` and `sizes`. If replacing the
initial picture, update the preload and its test together. Only the active
photo is rendered; subsequent photos are requested upon selection. The
existing first photo is eager/high priority, other slides use normal
priority. The frame dimensions are independent of the selected image.

With multiple slides, previous/next buttons wrap around and are keyboard
operable; the slide position is announced via a status region. There is
no autoplay, custom JavaScript, dependency or animation. All branding,
copy and anchors remain unchanged.

## Validation

The existing visual/Release comparison must keep all seven section
geometries and text; it checks single-slide parity, one early responsive
image request reused by Blazor, and existing History/Mission regressions.

A separate CI-only source archive receives three slides, using temporary
copies of existing AKF assets. Tests exercise mouse/keyboard navigation,
focus, wrapping, 44px controls, layout and on-demand requests at 320,
412, 900, 1350 and 1600px. The test archive and its sample assets never enter
the normal production publish. When real slides are added, adjust the
single-slide parity and fixture assertions to reflect the new intentional
design while retaining responsive preload and on-demand network checks.
