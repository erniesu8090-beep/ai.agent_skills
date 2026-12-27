---
name: nano-banana-parallax
description: Builds scroll-driven 4K multi-plane 2.5D parallax storytelling websites using Gemini Nano Banana 3 native transparency, a Node.js + sharp RGBA pipeline, and Playwright contrast QA. Use when creating an immersive scroll-driven 2.5D microsite or layered visual story.
license: Apache-2.0
metadata:
  author: Google Gemini
  origin: google-gemini/demolab
  version: "1.0.0"
---

# Nano Banana Parallax

Follow this five-stage workflow to plan, generate, engineer, and verify a
self-contained `4K` (`3840 x 2160`) scroll-driven parallax site.

--------------------------------------------------------------------------------

## 1. Plan the Whole Frame Before Generating Anything

Unless the user specifies otherwise, plan **5 to 6 scenes** organically from the
brief: a full-bleed opening cover, at least **3 distinct middle story scenes**,
and a closing finale. Before writing an image prompt or a line of code, draft a
**Shot, Sightline & Continuity Plan** covering four things:

1.  **Lead With a Full-Bleed Opening Cover (Giant Title + No Top Chrome at
    `p = 0`):** Make the first viewport hit like a cinema title card rather than
    a conventional webpage header:

    -   **Keep top chrome hidden at `p = 0`, then reveal only minimal corner
        anchors:** Leave the opening frame completely free of header elements
        (`opacity: 0; visibility: hidden; pointer-events: none` or `inert` so
        hidden controls are not Tab-focusable). Once scrolling starts, reveal
        only a transparent, bar-free corner header with generous top padding:
        the **brand wordmark top-left** (returns to top) and **`1-2` primary
        action buttons top-right** (opening `<dialog>` modals). Skip
        chapter-jump nav links and floating pill bars so the top-center
        photography stays completely unobstructed (only include section links if
        the brief explicitly asks for jump navigation).
    -   **Monumental Z-Sandwiched Cover Title:** Place a giant,
        subject-authentic cover title (brand name or main title sized boldly
        across the stage, e.g. `clamp(3.5rem, min(11vw, 18dvh), 11rem)`)
        **inside the shared `16:9` layer stack, sandwiched in Z-order between
        `z-scene` (behind) and a `z-mid` or `z-near` foreground layer (in
        front)**. Letting a foreground silhouette (an archway, architectural
        monolith, mountain ridge, product bottle, portrait subject, or
        overhanging boughs) partially overlap the bottom or outer edge of the
        huge letters - while keeping the title immediately readable - delivers
        unmistakable 2.5D depth on frame one (especially as subtle pointer
        parallax shifts the foreground across the type). As scroll begins, drift
        and fade the cover title out at its own mid-depth speed while the
        foreground pushes past the camera.

2.  **Target 3 Real Depth Planes Per Scene (`z-scene` + `z-mid` + `z-near`) &
    Block All Zones Together:** Design every chapter as one unified `16:9` frame
    so foreground depth, background focal features, and typography reinforce
    rather than crowd each other. Aim for **3 distinct visual image planes
    (`z-scene` + `z-mid` + `z-near`)** on the opening cover and most chapters
    (reserving 2-plane stacks only for tight macro or intimate beats where a
    third plane would feel crowded). Vary framing across chapters (diagonal
    counter-balance, left or right asymmetry, centered headline over open space,
    bottom-third cinema framing, overhead aperture, macro study, wide horizon):

    -   **Background hero & sightline (`z-scene` / `z-far`):** The primary focal
        landmark, person, object, or leading line and the open region where it
        reads unobstructed.
    -   **Midground subject plane (`z-mid`):** A grounded closer element bled
        off the bottom or side edge (table, doorway, plinth, subject silhouette,
        stone wall, bench) in an open counter-balance zone, drifting faster than
        `z-scene`.
    -   **Near-lens foreground frame (`z-near`):** Close framing elements
        `0.5-2m` from the lens along `1-2` outer borders or an aperture shell
        (foliage, overhanging eaves, architectural reveal, tools, pendant lamp,
        doorway frame) drifting `2x-3x` faster than `z-scene` with opposing
        pointer parallax and optional shallow-DOF bokeh.
    -   **Open copy pocket (with generous breathing room):** Optimize desktop
        framing for `16:9` (while keeping mobile clean and functional). Reserve
        a calm, low-detail area (sky, wall, shadow, open water) tall enough to
        hold the headline AND the **last line of body or footer text** cleanly
        on both `16:10` and `16:9` viewports, giving text generous inset margin
        from viewport edges or centering it cleanly in open space whenever the
        image allows instead of hugging the top-left corner by default.

3.  **Mix Three Within-Scene Depth Mechanisms:**

    -   **Window / aperture split:** A foreground interior, doorway, greenhouse
        frame, soundhole, or canopy (`z-near` with a transparent opening) over a
        separate `4K` distant world (`z-far`).
    -   **Near-lens edge framing:** Close elements `0.5-2m` from the lens along
        `1-2` outer borders drifting `2x-3x` faster than `z-scene`.
    -   **Midground subject separation:** Compose `z-scene` without the closest
        grounded object and place that subject on `z-mid` (bled off the bottom
        edge) in a simpler counter-balance zone.

4.  **Plan Continuous One-Way Transitions & Optional Optical Focus:** Carry
    camera momentum naturally in one physical direction between adjacent
    chapters (or open/close through a real barrier native to the space),
    ensuring every moving foreground layer clears `100%` of the viewport before
    culling. Treat the mechanisms below as **examples and inspiration, not a
    checklist to sample from** - invent whatever camera movement fits your
    subject:

    -   *Zooming forward* through an opening, window, or parted foliage already
        framing the outgoing scene until it clears the viewport.
    -   *Tracking laterally or tilting vertically* past a solid foreground
        element native to the space (column, tree trunk, wall pier, counter lip,
        ledge). When wiping behind a moving foreground object, keep both `4K`
        plates at `opacity: 1` and mask the incoming scene (`clip-path`) inside
        the object's opaque spine so there is no double-exposure ghosting.
    -   *Lifting an overhead element* (awning, curtain, *noren*, low bough) that
        is **already resting at the top of the outgoing scene** smoothly off the
        top edge as you step forward.
    -   *Parting symmetrical doors, shutters, or curtains* that close completely
        across the frame before swapping scenes behind the seam, then open
        cleanly offscreen (or to uncluttered outer flanks on mobile).
    -   *Pure camera pan or tilt* across shared sky, water, or darkness with
        zero wipe prop.
    -   *Selective optical focus (`1-3` moments, optional):* Defocus a close
        foreground layer (`filter: blur(...)`) as you zoom past it into sharp
        distance, softly rack-focus a detailed background behind a reading beat
        before racking back sharp, or add subtle bokeh to ultra-close edge
        props. Reset `el.style.filter = "none"` once blur drops near zero to
        free GPU surfaces.

--------------------------------------------------------------------------------

## 2. Craft Subject-Authentic Identity, Typography & Copy

Design the visual system freshly from first principles for the subject at hand
rather than adapting HTML, CSS, or layouts from prior builds.

-   **Copyright-safe inspiration intake:** Inspect any user-supplied moodboard
    images visually and distill their medium, texture, palette, and light
    direction into a 1-sentence text **Style Anchor**. Pass `--ref` only with
    your own generated `4K` scene plates (or user-owned subject/product assets
    explicitly meant to appear on screen).
-   **Subject-authentic typographic voice:** Pause before choosing fonts and
    match the typographic system to the subject's personality and audience.
    Consider bold geometric or neo-grotesk sans-only for modernist architecture
    or contemporary brands, condensed poster sans for music or outdoor events,
    characterful slab serif for craft workshops or bakeries, refined
    transitional or high-contrast serif for heritage venues or weddings, playful
    expressive display for illustrated stories, or clean humanist sans with
    technical accents for explainers. Let the imagery guide layout alignment
    (left, right, centered, or bottom-third) rather than repeating one fixed
    template.
-   **Warm, direct human copy:** Write like a real person welcoming a friend or
    customer, leaning on concrete product details rather than fluffy or vague
    sensory descriptions. Start every beat directly with a natural `4-8` word
    headline followed by `1-2` relaxed sentences. Write headlines that tell the
    visitor why this matters, what sets the subject apart, or what they will get
    out of it, instead of narrating what is already visible in the photo.
-   **Clear interactive hierarchy & full-screen finale:** Keep the opening cover
    free of top chrome and reveal only a bar-free corner header (wordmark
    top-left, `1-2` solid or crisply bordered CTA buttons top-right, generous
    top padding) once scrolling begins. Close on a complete multi-plane `4K`
    scene with clear controls that open native `<dialog>` modals when a menu,
    RSVP, schedule, or inquiry sheet is needed.
-   **Natural contrast first:** Default to `text-shadow: none` and transparent
    copy blocks by pairing high-contrast ink with calm negative space (`45-55%`
    uncluttered frame). When verification shows marginal contrast and
    repositioning or optical rack-focus is not suitable, add a soft, generously
    feathered `::before` `radial-gradient(closest-side, ...)` that fades to zero
    before any box edge is visible; reserve subtle `text-shadow` only as a rare
    fallback on an isolated line proven to need it.

--------------------------------------------------------------------------------


## 3–5. Asset Pipeline, Stage Engineering & QA Verification

Read [`references/parallax-engineering.md`](references/parallax-engineering.md) for the full Stage 3 (`4K` layer generation, `GEMINI_API_KEY` & Node.js/`sharp` setup, `scripts/layer_pipeline.mjs`), Stage 4 (elastic `16:9` framing & CSS/JS scroll choreography), Stage 5 (multi-viewport Playwright pixel-contrast QA via `scripts/qa_capture.mjs`), and Section 6 (Things to Avoid).

Also consult [`references/prompt-recipes.md`](references/prompt-recipes.md) before authoring Nano Banana 3 transparent cutout prompts.
