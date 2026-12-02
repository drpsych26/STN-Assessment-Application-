# STN brand identity and visual-fidelity control

**Status:** Controlled implementation specification  
**Owner:** Supportive Therapy Network Limited (STN)  
**Effective review date:** 4 November 2026  
**Source of truth:** Owner-supplied STN logo and website / assessment reference images in the project record, plus the approved v2.6 HTML source.

## Non-negotiable identity

Use the supplied STN artwork as-is. Do not redraw, regenerate, trace, recolour, crop into a different composition, substitute, or approximate the brain mark or wordmark.

The approved identity shown in the supplied references is:
- Purple line-art human head / brain symbol.
- Black logo field / background.
- White serif wordmark: **SUPPORTIVE THERAPY NETWORK LTD**.
- White, letter-spaced tagline: **REHAB · RIGHT**.
- Purple brand accent on a near-black website background, with white primary headings and restrained lavender secondary text.

The reference palette records purple accent `#AF2CFF`. Preserve the supplied artwork's own pixel colours rather than recolouring the logo to match a CSS token.

## Canonical logo source and integrity

The full logo artwork is embedded as `LOGO_FULL_DATAURI` in the supplied source HTML under `reference/source-html/`. That embedded artwork is the current source reference; it is not permission to replace it with a newly generated asset.

**Canonical extracted asset:** `assets/brand/stn-logo-original.png` — extracted byte-for-byte from `LOGO_FULL_DATAURI` in `reference/source-html/Supportive Therapy Network - Whole Person Initial Assessment.html` (source Git blob `47faab1e9fa4f197f9478450c452969bd286f4a0`). The extracted file is a PNG, 700 × 280 pixels, 54,737 bytes; Git blob SHA-1 `0c0e4f86ce6f3e1d143ad96b94c83aa6290a49cc`. The PNG signature and dimensions were verified by reading the committed asset back from GitHub. File SHA-256: `93beeea13e34045240a76f975eef99840b9bd86e5f87383a361b1fca40a7f1e3` (computed from the extracted PNG bytes and independently verified against the downloaded CI artifact). Cross-product placement verification remains outstanding.

Until that task is completed:
- Keep the original embedded artwork intact in the source HTML.
- Use `assets/brand/stn-logo-original.png` as the canonical standalone copy; do not replace it with a re-encoded or recreated image.
- Do not introduce a different logo file or a text-only substitute.
- Keep logo aspect ratio; use contain-style sizing and no distortion.
- Use the same artwork for header and hero placements. Scaling may differ; artwork must not.
- Do not place a purple glow, gradient, filter, mask or other effect over the logo artwork itself.

## Product-specific presentation

### Public website
Preserve the supplied website reference: dark/near-black canvas, purple accent, white high-contrast headline, restrained lavender navigation and copy, and the original STN logo. Preserve the wording and information architecture in the approved reference, including:
- “Support that sees the whole person.”
- Services, Our approach, Safety and Contact navigation.
- Human-led support and whole-person framing.
- Explicit development-stage / service-availability qualifications until service operations are verified.

### Clinical assessment application
The assessment product must remain recognisably STN-branded without sacrificing clinical usability:
- Use the original logo artwork without modification.
- Keep question wording, response scales, order, branching, safety content and clinical workflow controlled by the approved source specification—not by visual redesign.
- Maintain legible contrast, keyboard focus, responsive layouts and accessible control states.
- Keep decoration subordinate to clinical content. Do not use colour alone to communicate risk or clinical status.
- Any departure from the supplied approved v2.6 HTML must be recorded and accepted through version control; do not silently simplify or substitute screens.

## Fidelity acceptance checks

A release candidate is not an exact visual match until all of these are evidenced:
1. The canonical logo asset is extracted from the approved source and SHA-256 recorded.
2. Header, hero, app login/dashboard and report placements use the same canonical asset.
3. Logo aspect ratio, colour, wordmark, tagline, clear space and legibility match the supplied reference.
4. Website sections and approved UI labels are compared against the owner-supplied screenshots and source HTML.
5. Phone, tablet and desktop screenshots are reviewed at documented viewport sizes.
6. Automated visual regression checks cover critical screens; any accepted difference is recorded.
7. No clinical content, questions, scoring, safety rules or routing changed as part of a branding-only update.

## Rights and usage boundary

This brand specification records the intended identity; it does not establish who legally owns the logo, whether a trademark is registered, or whether any contributor has assigned rights to STN. Those matters remain governed by `docs/legal/IP-AND-LICENSING-REGISTER.md` and signed evidence held in restricted company records.

Do not publish or sublicense the logo or other STN-owned materials under an open-source licence unless STN has separately approved that grant in writing. Third-party fonts, icons, imagery and software retain their own licence terms.


## Flutter application presentation tokens — v2.6 reference

The colour, surface, body/display font families, navigation treatment and hero illumination are taken from the current STN website shared stylesheet, `drpsych26/STN-Website/assets/css/site.css`. The v2.6 assessment prototype remains the source for assessment workflow and content. Flutter font sizes and spacing below are implementation translations for phone/tablet/desktop use, not a claim that the website CSS uses identical pixel sizes.

| Token | Approved value | Use |
|---|---:|---|
| Brand purple | `#AF2CFF` | Primary action, active focus, restrained accent |
| Purple dim | `#7C1FC9` | Secondary accent / progress gradient |
| Canvas | `#08070A` | App background |
| Panel | `#14121B` | Main cards and surfaces |
| Raised panel | `#1B1723` | Inputs and selected option surfaces |
| Primary text | `#F7F4FA` | Headings and question text |
| Secondary text | `#C8BFD0` | Supporting copy |
| Faint text | `#9A91A3` | Metadata and secondary labels (reduced contrast intentionally reserved for nonessential metadata) |
| Divider | `#332A3C` | Borders and separators |
| Alert red | `#FF4D5E` | Safety alert state, never colour-only |
| Caution amber | `#F5B942` | Caution / incomplete information |
| Positive green | `#3ED598` | Positive state, never colour-only |
| Card radius | `18px` | Website-aligned cards and major panels |
| Input radius | `10px` | Form fields |
| Primary button | Pill / stadium | Website-aligned primary and secondary actions |

### Typography and sizing

- Body/UI family: **Manrope**, with a system sans-serif fallback.
- Display/section heading family: **Source Serif 4**, with a serif fallback.
- Hero heading: 32px, 600 weight, 1.18 line height.
- Section heading: 23px, 600 weight.
- Body lead: 15px; question text: 15.5px.
- Option labels and action text: 14.5px.
- Metadata: 11–13px.
- Use 26px × 24px card padding on desktop; 20px × 17px on narrow mobile layouts.
- Use 18px vertical question spacing, 11–14px option padding and 8px option gaps.
- Keep the main assessment column at approximately 720px maximum width; use 14px horizontal gutters on narrow phones and 20px on wider viewports.
- Preserve a 40px header logo and a larger centred hero logo (110px in the HTML prototype; Flutter scales it down modestly where screen height requires).

### Lighting, surfaces and motion

The approved website uses a near-black canvas with a radial plum illumination from the upper-right / upper-centre hero region. Cards remain flat, dark panels with a fine low-contrast border; avoid heavy shadows, bright gradients, glass effects or glow over the logo. Purple glow may be used only as a subtle UI selection/focus treatment. Respect reduced-motion preferences and provide a visible keyboard-focus outline.

### Flutter implementation record

The Flutter theme and dashboard now implement the website palette, typography hierarchy, card treatment, radial canvas illumination, responsive 760px content column, original logo in the app header and hero, pathway labels and consistent assessment entry cards. A shared responsive page frame is applied to the initial assessment, screening, profiles, results, report detail, clinician sign-in, clinician workspace and Stage 2 formulation screens. The original logo and bundled Manrope / Source Serif 4 font assets are copied and registered by the maintained `apply_assets.py` build step; clinician screens receive the shared frame through `apply_clinician_api.py`.

**Font asset implementation:** Manrope and Source Serif 4 font binaries and their SIL Open Font License notices are already maintained under `implementation-patches/flutter-v4/assets/fonts/`. The existing `apply_assets.py` workflow copies these fonts and the canonical logo into the restored Flutter source and registers them in `pubspec.yaml`. The UI PR relies on that existing workflow; do not create a second standalone pubspec manifest. Confirm the font-copy and registration steps in the candidate CI run before visual sign-off.

### Remaining visual acceptance evidence

Before visual sign-off, generate and review screenshots from the actual Flutter release candidate at documented phone, tablet and desktop sizes. Compare the login/dashboard, initial assessment, safety, screening, integrated results, clinician review, care plan and report screens against the approved v2.6 source. Verify that the canonical logo appears in header, hero, clinician entry and report surfaces; check clipping, text scaling, keyboard focus, contrast and dark/light ambient settings. Record accepted differences. No visual change may silently alter question text, response order, routing, safety behaviour, scoring or diagnostic decision logic.
