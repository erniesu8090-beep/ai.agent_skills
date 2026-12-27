# Nano Banana Parallax — Engineering & QA Details (Stages 3–5)

> Split verbatim from upstream `google-gemini/demolab` `skills/nano-banana-parallax/SKILL.md` (Apache-2.0) to keep the main `SKILL.md` under the 24 KB limit.

## 3. Generate & Check `4K` Assets Layer-by-Layer

Install the Node.js asset pipeline and Playwright QA dependencies once before
generating:

```bash
cd {skill_dir}/scripts && npm install && npx playwright install chromium
```

Use `{skill_dir}/scripts/layer_pipeline.mjs` alongside the Style Anchor examples
and prompt recipes in [prompt recipes](references/prompt-recipes.md). Prefer
sequential `4K` generation calls (or at most `2` concurrent, falling back to
sequential on rate-limit or HTTP errors) to stay within API rate limits and
avoid 4K request timeouts.

### API Key & Environment Setup

`layer_pipeline.mjs` uses the official `@google/genai` SDK and reads credentials
strictly from the user's environment at asset-generation time (the shipped
static site makes zero runtime API calls and contains no keys):

-   **Environment variable:** Export `GEMINI_API_KEY` (or `GOOGLE_API_KEY`),
    with optional `GEMINI_IMAGE_MODEL` (defaults to `gemini-nano-banana-3`). If
    you store your key in a local `.env` file outside the repository, pass
    `node --env-file=.env {skill_dir}/scripts/layer_pipeline.mjs ...`. Keep keys
    out of source code, CLI flags, repositories, and `dist/`. If no key is set,
    ask the user to export one before generating.

1.  **Step A - Generate `z-scene` with all spatial zones explicit:** State where
    the focal landmark sits, where the tall uncluttered copy pocket sits, and
    which corner/borders stay simpler for `z-mid` and `z-near`. Pass
    `--background opaque` for opaque base plates:

    ```bash
    node {skill_dir}/scripts/layer_pipeline.mjs generate \
      --background opaque \
      --prompt "<Complete 4K scene encoding hero sightline + tall uncluttered copy pocket + simple corner/margin zones for z-mid and z-near>" \
      --out work/s1_scene_raw.png
    node {skill_dir}/scripts/layer_pipeline.mjs export-base \
      --src work/s1_scene_raw.png \
      --out assets/layers/s1-scene-3840.webp
    ```

2.  **Step B - Inspect `z-scene` visually BEFORE prompting `z-mid` / `z-near`:**
    Image generators drift, so check two gates immediately after `z-scene`
    renders:

    -   **Sightline & foreground pockets:** Confirm the hero sightline is open
        and the planned `z-mid` / `z-near` zones are unobstructed. If a great
        landmark landed in your planned foreground zone, re-generate `z-scene`,
        pan within overscan, or move that layer to an open counter-balance
        corner before Step C.
    -   **Last-line vertical clearance:** Trace where the **lowest line of body,
        CTA, or address text** will sit on a short-height `16:9` screen
        (`1366x768`, where nav + headline + body/actions typically span `10%` to
        `56-62%` of viewport height). If a dark treeline, high horizon, or busy
        mid-scene ledge sits inside that band, fix it now by re-rolling with a
        lower horizon or planning optical rack-focus / a soft veil.

3.  **Step C - Generate BOTH `z-mid` and `z-near`
    (`--background transparent --ref work/sN_scene_raw.png`), clean RGBA &
    measure bounds:** Build a true 3-plane stack (`z-scene` + `z-mid` +
    `z-near`) on the opening cover and most chapters so depth reads unmistakably
    throughout every rest window. Always pass `--background transparent` on
    foreground `z-mid`, `z-near`, and transition `z-wipe` layers so
    `gemini-nano-banana-3` returns a native 4-channel RGBA PNG. Match
    `z-scene`'s exact **camera elevation angle, real-world physical scale
    relative to nearby objects, and believable surface contact** (avoiding
    top-down cutouts over eye-level rooms, oversized props next to furniture, or
    legless tables floating over water):

    ```bash
    # Midground grounded subject (z-mid)
    node {skill_dir}/scripts/layer_pipeline.mjs generate \
      --background transparent \
      --prompt "<Bottom-bled grounded midground subject in the confirmed open counter-balance zone>" \
      --ref work/s1_scene_raw.png \
      --out work/s1_mid_raw.png
    node {skill_dir}/scripts/layer_pipeline.mjs clean-rgba \
      --src work/s1_mid_raw.png \
      --bleed 12,16,14 \
      --out assets/layers/s1-mid-3840.webp
    node {skill_dir}/scripts/layer_pipeline.mjs inspect-alpha \
      --src assets/layers/s1-mid-3840.webp

    # Near-lens edge frame or aperture shell (z-near)
    node {skill_dir}/scripts/layer_pipeline.mjs generate \
      --background transparent \
      --prompt "<Close-up outer-margin framing element or aperture shell anchored to opposite border(s)>" \
      --ref work/s1_scene_raw.png \
      --out work/s1_near_raw.png
    node {skill_dir}/scripts/layer_pipeline.mjs clean-rgba \
      --src work/s1_near_raw.png \
      --bleed 12,16,14 \
      --out assets/layers/s1-near-3840.webp
    node {skill_dir}/scripts/layer_pipeline.mjs inspect-alpha \
      --src assets/layers/s1-near-3840.webp
    ```

    *(Use `clean-rgba --flip-x` if mirroring a foreground cutout into the
    opposite corner improves balance and directional light still matches; if
    sunlight is strongly one-sided, re-generate that layer for its target corner
    instead. For symmetrical parting doors or shutters, pass `--split-left` and
    `--split-right` to `clean-rgba` to export each half cleanly.)*

--------------------------------------------------------------------------------

## 4. Engineer the Stage & Elastic Framing

-   **Fixed stage + shared `16:9` overscan container:** Use a
    `position: fixed; inset: 0;` full-viewport stage over a scroll-height spacer
    (avoids Chromium's HiDPI `position: sticky` clip limits on tall scroll
    tracks). Stack all `16:9` layers inside one shared `16:9` cover-sized
    container with slight overscan (around `6-10%`) so foreground cutouts stay
    aligned with `z-scene` across aspect ratios and subtle parallax does not
    expose empty viewport edges.
-   **Height-aware copy scaling:** Tie display sizes and vertical offsets to
    both width and height (e.g., `clamp(..., min(3.2vw, 5.2dvh), ...)`) so copy
    compresses gracefully on shorter `16:9` laptop screens instead of dropping
    into bottom-anchored foreground props or mid-frame horizons.
-   **Asymmetric edge-clamp + scene pan:** On edge-anchored RGBA cutouts, clamp
    only *inward* travel so cut borders stay offscreen; allow unrestricted
    *outward* tucking (`+tx` right-anchored, `-tx` left-anchored, `+ty`
    bottom-anchored, `-ty` top-anchored, freely `10-30%+` past the anchored
    edge) because inner-facing edges are already transparent. Combine this with
    intentional `z-scene` pan offsets within overscan (`scale(1.12-1.22)` gives
    `+-6%-11%` clean pan headroom) to open sightlines around key landmarks.
-   **Reliable `4K` loading, strict wipe boundaries & culling:** Omit
    `decoding="async"` on layer `<img>` tags so newly revealed `4K` WebPs render
    immediately without blank flashes, and asynchronously warm-decode offscreen
    `4K` layers (`img.decode()`) after Beat 0 boots. Activate each incoming
    scene strictly inside its wipe or closed-door window (with zero
    pre-activation padding before `clip-path` engages) so later-DOM scenes
    cannot flash unclipped on top of the outgoing scene. Cull layers
    (`visibility: hidden`, clearing `will-change` and resetting `filter: none`)
    only once `100%` occluded or outside the viewport, keeping `<= 6` active
    `4K` textures at any scroll `p`. Gate the boot loader strictly on
    `img.complete && img.naturalWidth > 0` (`load` + `error` + timeout) for
    Beat-0 layers instead of `Promise.all(img.decode())`; in `?screenshot=1`
    mode hide it immediately with `display: none` so fade frames do not ghost
    into QA captures.
-   **Reversible state & motion accessibility:** Drive all transforms,
    visibility, and active nav states as a pure reversible function of scroll
    progress `p`. Give `z-scene`, `z-mid`, and `z-near` distinct scroll speeds
    plus subtle opposing fine-pointer parallax (disabled on `pointer: coarse`
    and `prefers-reduced-motion: reduce`). Wire every visible button and link to
    a real scroll jump or `<dialog>` action.

--------------------------------------------------------------------------------

## 5. Verify Across Viewports & Run Pixel-Contrast QA

1.  **Deterministic QA hooks in `app.js`:** Support `?p=<0..1>`, `?screenshot=1`
    (disables scroll smoothing, hides `#stage-loader` immediately once visible
    `<img>` load and `document.fonts.ready` resolves, waits 2
    `requestAnimationFrame` ticks, sets `document.body.id = "screenshot-ready"`,
    and optionally populates `window.__QA_TEXT_BOXES__` with visible text boxes
    `{label, color, fontSize, fontWeight, x0, y0, x1, y1}`), and
    `?reducedMotion=1`.

2.  **Run Playwright multi-viewport capture + automated pixel-contrast QA in one
    pass:** Start a local static preview server (e.g. `npx serve -l 8124 .` or
    `python3 -m http.server 8124`) and run `{skill_dir}/scripts/qa_capture.mjs`.
    It captures `1440x900` (`16:10`), `1366x768` (short-height `16:9` laptop),
    `390x844` (mobile portrait for visual review), `?reducedMotion=1` (with
    `prefers-reduced-motion: reduce` emulated), and transition boundary frames
    (`start - 0.001`, `start`, `25%`, `50%`, `95%`), extracts visible DOM text
    bounding boxes + computed colors directly from each page, and runs
    `check-contrast` automatically on the desktop viewports (`1440x900` and
    `1366x768`):

    ```bash
    node {skill_dir}/scripts/qa_capture.mjs \
      --url "http://localhost:8124" \
      --out-dir "./qa-captures" \
      --chapters "0.00,0.06,0.22,0.44,0.66,0.88,0.98" \
      --transitions "0.14:0.20,0.36:0.42,0.58:0.64,0.80:0.86" \
      --cover-allow-busy-bg
    ```

3.  **Standalone pixel-contrast check (`layer_pipeline.mjs check-contrast`):**
    Visual skimming reliably misses low-contrast small text and partial treeline
    overlaps. You can also run `check-contrast` directly on any screenshot
    (using `--boxes <json>` or inline
    `--region "label|#HEX|x0,y0,x1,y1|font_px"`):

    ```bash
    node {skill_dir}/scripts/layer_pipeline.mjs check-contrast \
      --image ./qa-captures/qa_169_p0_000.png \
      --boxes ./qa-captures/qa_169_p0_000_boxes.json
    ```

    `check-contrast` checks median WCAG 2.1 contrast (`>= 4.5:1` body/small
    text, `>= 3.0:1` large display), worst-15% pixels, `3x2` spatial sub-cell
    minimums, bottom-30% last-line contrast, and background luminance variance
    (`bg_std`, flagging horizon/clutter crossings), exiting non-zero on any
    failure. Fix all failures and re-run until green. *(For a monumental opening
    cover title intentionally tucked partially behind a foreground silhouette,
    pass `--cover-allow-busy-bg` in `qa_capture.mjs` to scope the relaxation to
    the cover title only; in standalone `check-contrast`, `--allow-busy-bg`
    applies globally to all audited regions, so pass it only when auditing a
    single cover-title region while keeping strict full checks on all body
    beats, chapter headlines, buttons, and nav links.)*

4.  **Side-by-side visual review:** Visually inspect each chapter's raw
    `sN-scene-3840.webp` plate alongside its live `1440x900`, `1366x768`,
    `390x844`, and `?reducedMotion=1` captures (including right around scene
    culling boundaries) to confirm:

    -   **Cohesive photograph test:** Step back and ask whether each composite
        could plausibly be one real photograph shot with one camera. Rescale,
        reposition, or re-generate any `z-mid` / `z-near` layer whose
        perspective angle, physical scale relative to nearby objects, or missing
        ground contact breaks believability.
    -   Unobstructed hero sightlines (standalone composites can look
        photorealistic even after hiding `z-scene`'s best landmark, so always
        check against the raw plate to confirm no foreground layer covers a
        face, peak, landmark, or focal detail).
    -   **Last-line clearance & generous spacing:** The bottom edge of the
        lowest line of body, button, or address text clears any horizon,
        treeline, or foreground prop on both `1440x900` and `1366x768`, with
        comfortable breathing room from the viewport edges rather than hugging
        corners when open space permits.
    -   Visible within-scene parallax between early and late chapter captures,
        clean one-way transitions with **zero pre-wipe boundary flashes**
        (inspect `start - 0.001` and `start` right at each transition seam
        alongside `25%`, `50%`, `95%`), and zero mid-screen culling pops.

5.  **Clean delivery:** Build in a clean project directory, prune unreferenced
    `work/` and temporary QA capture files from the production static bundle
    (`index.html`, `styles.css`, `app.js`, `assets/`), verify the clean bundle
    with a local preview server (`npx serve .` or any static dev server), and
    deliver the self-contained static directory ready for any static host.

--------------------------------------------------------------------------------

## 6. Things to Avoid

Keep the visual craft, motion, and copy effortless by steering clear of these
common failure patterns:

**Visual & Motion Pitfalls**

-   **Flat 1-layer chapters, 2-layer monotony, or fake CSS gradient-veil
    parallax:** Target `3` real visual planes (`z-scene` + `z-mid` + `z-near`)
    on the opening cover and most chapters so depth feels lush rather than a
    single foreground prop over a backdrop.
-   **Cluttered opening covers:** Keep the top navigation bar hidden at `p = 0`
    so the giant cover title and 3-plane hero image land cleanly on arrival,
    revealing navigation once scrolling starts.
-   **Isolated cutouts on plain color washes or floating unanchored
    mid-screen:** Ground every chapter (including the finale) on a complete `4K`
    full-bleed environment, and bleed foreground cutouts cleanly off `1-2` outer
    edges so cut seams stay invisible. *(Exception: uniform deep-water abyssal
    columns or cut-paper collages where floating planes are intrinsic to the
    medium, and even there the base plate should be richly textured.)*
-   **Same-edge "yo-yo" transition wipes:** Dropping a prop in from an edge and
    pulling it straight back out the same edge (`Math.sin(Math.PI * t)`) looks
    mechanical. Keep transitions strictly one-way or symmetrical doors.
-   **Unmotivated arches, 3-sided U-frames, sharp-room opacity crossfades, or
    fake RGBA fog/steam cutouts:** Bake atmosphere directly into the `4K` plate
    and hide scene swaps behind solid spines or closed doors.

**Copy & UI Clutter**

-   **Eyebrows or kickers above headlines:** Start beats directly with the
    headline; kickers add noise and frequently fail contrast.
-   **UI numbering or Roman numerals** (`01`, `02`, `I`, `II`, `Stage 1`,
    `01 / 04`) in nav links, chapters, cards, or timelines: Name sections in
    plain words (only factual quantities belonging to the story belong in
    prose).
-   **Scroll cues** (`Scroll to explore`, animated mouse icons), **em-dashes
    (`U+2014`) / en-dashes (`U+2013`)** (use periods, commas, colons, or regular
    hyphens `-`), and **pure `#000000` / `#ffffff` tokens**.
-   **Heavy top navbars & chapter-jump clutter:** Avoid floating pill navbars,
    opaque full-width header strips, or unnecessary middle chapter-jump links
    across the top of full-bleed photography. Once scrolling begins, stick to a
    transparent wordmark top-left and `1-2` clean CTA buttons top-right.
-   **Underline clutter:** Stacking underlines across links and actions makes
    screens look busy; prefer clean buttons or un-underlined links.
-   **Overused AI mood clichés:** Avoid repetitive atmospheric filler words like
    `"quiet"`, `"quietly"`, `"unhurried"`, `"whisper"`, or `"honest"` (unless
    literally relevant) in headlines and body copy.
-   **Generic template chrome:** Version stamps (`v1.0`, `BETA`), decorative
    status dots, rotated vertical text, `<br>`-*italic* headline splits,
    excessive middle-dots (`<= 1` per line), overlaid tags or fabricated photo
    credits on imagery, atmospheric time/weather strips unrelated to the brief,
    or fake `<div>`-drawn product UI mockups.
