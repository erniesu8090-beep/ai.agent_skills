---
name: frontend-suite
description: "前端 UI/UX 設計、去 AI 樣板味品質閘門與 9 步翻修、主題配色、元件開發與靜態／Playwright 驗證全功能套件。Comprehensive frontend UI/UX design, theming, component engineering, anti-AI-slop quality gates (Floor/Reflex/Finish), unslop 9-pass polishing, Audit/Redesign/Study modes, and verification suite."
license: Apache-2.0
---

# Frontend Suite (UI/UX Design, Anti-Slop Gates, Unslop Polishing, Scaffolding & Verification)

This skill provides a unified, production-grade toolkit for designing, auditing, unslopping, redesigning, building, and verifying modern web user interfaces and interactive artifacts—integrating Anthropic frontend engineering patterns, Google Gemini `gemini-frontend-design` format-fit and typography discipline, `heydamir/unslop` 9-pass refurbishment, `Nutlope/hallmark` v2 quality gates, and `google-labs-code/stitch-skills` offline `DESIGN.md` & atmosphere spectrum methodology.

## Five Pillars Architecture

Depending on your task, refer to the corresponding sub-guide in `references/`:

| Pillar | Focus | Primary Sub-Guide | Key Assets / Scripts |
|---|---|---|---|
| **1. Visual Design & Aesthetic Direction** | Format-fit opening screens, 3-size body discipline, subject-driven color spectrum (no forced beige/slate), `DESIGN.md` spec & prompt translation | `references/gemini-frontend-design.md`<br>`references/design-principles.md`<br>`references/design-system-spec.md` | Opinionated aesthetic, typography & `DESIGN.md` guidelines |
| **2. Anti-Slop Gates & Refurbish Polish** | Pre-flight, Hero-first, Floor/Reflex/Finish gates, Audit/Redesign/Study + 9-pass unslop | `references/anti-slop-gates.md`<br>`references/unslop-audit.md` | `scripts/slop_lint.py` & redline checklist |
| **3. Color Palettes & Font Pairing** | 10 curated themes, custom theme generation, Graphite/Warm/Ink tokens & nested radius formula, offline BM25 design lookup | `references/theme-factory.md`<br>`references/ux-audit-and-steering.md` | `themes/*.md`, `themes/theme-showcase.pdf`, `scripts/search.py`, `data/*.csv` |
| **4. Component Engineering & Bundling** | React 18, TypeScript, Vite, Tailwind, 40+ shadcn/ui, single-file HTML, Stitch multi-page handoff & 2.5D parallax | `references/web-artifacts.md`<br>`references/stitch-and-parallax.md` | `scripts/init-artifact.sh`, `scripts/bundle-artifact.sh`, `scripts/shadcn-components.tar.gz` |
| **5. Static & Browser Verification** | Static slop linting, Playwright 6-viewport audit, browser automation, multi-viewport RWD checks | `references/webapp-testing.md` | `scripts/slop_lint.py`, `scripts/audit_ui.py`, `scripts/with_server.py`, `examples/*.py` |

---

## Workflow Router: Choose Your Mode

| Mode | When to Use | Core Rule & Sub-Guides |
|---|---|---|
| **Mode A — New Build (0 → 1)** | Building a fresh app, dashboard, landing page, or interactive HTML tool | Follow **Recommended Golden Workflow** below (Pre-flight → Atmosphere Spectrum & `DESIGN.md` → Theme → Hero-first → Build → Verify). Use `references/design-system-spec.md` to translate vague requests into structured UI specs. |
| **Mode B — Audit (唯讀體檢)** | Inspecting an existing screen/code for AI slop, accessibility, or layout flaws | Run `scripts/slop_lint.py` + `references/anti-slop-gates.md` & `references/unslop-audit.md`; classify as `Heavy slop` / `Light slop` / `No slop` and output a prioritized report **without modifying source files**. |
| **Mode C — Redesign / Polish (既有介面安全翻新)** | Cleaning up or overhauling an existing vibecoded / AI-slop interface | 1. Lock **Redesign Invariants** in `references/anti-slop-gates.md` (preserve all `<a href>`, `<form>`, input names/IDs, handlers, and real data).<br>2. Confirm **5-Line Direction Gate** (`Product`, `Character`, `World`, `Moments`, `Signature`) and execute the **9 Ordered Passes** in `references/unslop-audit.md`: **Spacing (4px grid) → Color → Icons → Copy → Type → Layout → Details → Visuals → Motion**.<br>3. Run `scripts/slop_lint.py` & checklist verification. |
| **Mode D — Study (參考 DNA 萃取與 `DESIGN.md` 反推)** | User supplies a reference site, screenshot, or existing frontend source code | Extract color ratios, type scale, spacing rhythm, and focal restraint (`references/anti-slop-gates.md`), and output or reverse-engineer a semantic `DESIGN.md` (`references/design-system-spec.md`) to lock cross-page consistency—never clone templates verbatim. |

---

## Mode A: Recommended Golden Workflow (New Build)

### Step 1: Pre-flight & Aesthetic Grounding
- **Inventory & Truthfulness**: Read existing project tokens/styles first; ask the user for missing real copy, metrics, or images—never invent fake testimonials or placeholder stats.
- **Subject-Driven Direction (No Forced Defaults)**: Choose palette, contrast, and layout rhythm from the product's real materials and audience—do **not** hardcode warm beige (`#FAF7F2`) or tech slate dark (`#0F172A`) as a universal reflex. Follow `references/gemini-frontend-design.md`: skip `100vh` marketing heroes on dashboards/tools/docs/news pages, lock at most 3 body font sizes (`tabular-nums` instead of a 3rd monospace font), remove decorative eyebrows/non-interactive chips/card-in-card cages, and avoid generic purple gradients or `transition: all`.
- **Optional Reference**: Warm off-white (`#FAF7F2`/`#F6F4EE`) + graphite charcoal (`#1E2022`) + `1px` warm borders remains one optional reference for dense internal dashboards when no style is specified.
- *Details*: See `references/gemini-frontend-design.md`, `references/design-principles.md`, and `references/anti-slop-gates.md`.

### Step 2: Select Theme & Typography
- **Choose from 10 Curated Themes** (or use project/global palette): Inspect `themes/theme-showcase.pdf` or `themes/<theme-name>.md` (`arctic-frost`, `botanical-garden`, `desert-rose`, `forest-canopy`, `golden-hour`, `midnight-galaxy`, `modern-minimalist`, `ocean-depths`, `sunset-boulevard`, `tech-innovation`).
- **Custom Theme**: Follow `references/theme-factory.md` to define `:root` semantic tokens with 4–6 cohesive hex values and distinct display/body fonts.

### Step 3: Hero-First Isolation & Component Scaffolding
- **Hero-First Gate**: Build and inspect the Hero section in isolation first; expand into secondary sections only after visual hierarchy and tone pass review.
- **Full Stack Scaffolding (when React+shadcn is needed)**:
  ```bash
  bash scripts/init-artifact.sh <project-name>
  cd <project-name>
  ```
  Sets up React 18 + TypeScript + Vite + Tailwind CSS + 40+ pre-installed `shadcn/ui` components (Radix UI) with `@/` path aliases. For lightweight tools or controlled environments, single-file HTML + vanilla JS/Tailwind is equally supported.
- *Details*: See `references/web-artifacts.md`.

### Step 4: Bundle to Standalone HTML (Optional)
- **Compile & Inline Everything** (for React artifact projects):
  ```bash
  bash scripts/bundle-artifact.sh
  ```
  Creates a self-contained `bundle.html` ready for distribution or preview.

### Step 5: Static Linting & Multi-Viewport Verification
1. **Static Anti-Slop Check** (zero Node.js dependency, runs anywhere with Python 3):
   ```bash
   python scripts/slop_lint.py <html_or_dir>
   ```
   Resolve all **FLOOR** failures (`:focus-visible`, `prefers-reduced-motion`, viewport meta, `transition: all`, fake placeholder copy) and review **REFLEX** flags.
2. **Offline Design Knowledge Lookup (optional)**:
   ```bash
   python scripts/search.py "<query>" --domain color --max-results 2
   ```
   Queries 11 local CSV domains (`data/*.csv`) via zero-dependency BM25 with Traditional Chinese aliases and `#RRGGBB` reverse lookup.
3. **Dynamic Browser & 6-Viewport Audit**:
   Run `python scripts/audit_ui.py --html dist/index.html --out scratch/ui_audit` (or `python scripts/audit_ui.py --self-test`), or use `scripts/with_server.py` to run Playwright checks across desktop (`1440px`), tablet (`768px`), and mobile (`375px`) viewports to verify zero horizontal overflow, >=44px touch targets, and live screenshots.
- *Details*: See `references/webapp-testing.md`.
