# Theme Factory Skill

This skill provides a curated collection of professional font and color themes themes, each with carefully selected color palettes and font pairings. Once a theme is chosen, it can be applied to any artifact.

## Purpose

To apply consistent, professional styling to presentation slide decks, use this skill. Each theme includes:
- A cohesive color palette with hex codes
- Complementary font pairings for headers and body text
- A distinct visual identity suitable for different contexts and audiences

## Usage Instructions

To apply styling to a slide deck or other artifact:

1. **Show the theme showcase**: Display the `theme-showcase.pdf` file to allow users to see all available themes visually. Do not make any modifications to it; simply show the file for viewing.
2. **Ask for their choice**: Ask which theme to apply to the deck
3. **Wait for selection**: Get explicit confirmation about the chosen theme
4. **Apply the theme**: Once a theme has been chosen, apply the selected theme's colors and fonts to the deck/artifact

## Themes Available

The following 10 themes are available, each showcased in `theme-showcase.pdf`:

1. **Ocean Depths** - Professional and calming maritime theme
2. **Sunset Boulevard** - Warm and vibrant sunset colors
3. **Forest Canopy** - Natural and grounded earth tones
4. **Modern Minimalist** - Clean and contemporary grayscale
5. **Golden Hour** - Rich and warm autumnal palette
6. **Arctic Frost** - Cool and crisp winter-inspired theme
7. **Desert Rose** - Soft and sophisticated dusty tones
8. **Tech Innovation** - Bold and modern tech aesthetic
9. **Botanical Garden** - Fresh and organic garden colors
10. **Midnight Galaxy** - Dramatic and cosmic deep tones

## Theme Details

Each theme is defined in the `themes/` directory with complete specifications including:
- Cohesive color palette with hex codes
- Complementary font pairings for headers and body text
- Distinct visual identity suitable for different contexts and audiences

## Application Process

After a preferred theme is selected:
1. Read the corresponding theme file from the `themes/` directory
2. Apply the specified colors and fonts consistently throughout the deck
3. Ensure proper contrast and readability
4. Maintain the theme's visual identity across all slides

## Create your Own Theme
To handle cases where none of the existing themes work for an artifact, create a custom theme. Based on provided inputs, generate a new theme similar to the ones above. Give the theme a similar name describing what the font/color combinations represent. Use any basic description provided to choose appropriate colors/fonts. After generating the theme, show it for review and verification. Following that, apply the theme as described above.

---

## Quantitative Design Tokens（選用量化色階與嵌套圓角）

> **主題中立原則**：下方 Graphite／Warm／Ink 僅作為可選的中性灰階參考，**不寫死為所有專案預設**；請一律依產品主題、受眾與 `DESIGN.md` 挑選底色與強調色。

### 三層中性灰階參考（Dark / Light）

| 角色 | Graphite（中性工具參考） | Warm（人文／紙感參考） | Ink（科技／夜間參考） |
|---|---|---|---|
| **Page BG（Dark / Light）** | `#141415` / `#fafafa` | `#161513` / `#f7f4ee` | `#0b0d14` / `#f5f7fa` |
| **Card（Dark / Light）** | `#19191b` / `#ffffff` | `#1c1a18` / `#fdfbf7` | `#11141c` / `#ffffff` |
| **Raised（Dark / Light）** | `#232325` / `#f4f4f5` | `#262421` / `#efe9df` | `#1a1e28` / `#eceff4` |
| **Primary text（Dark / Light）** | `#ededed` / `#171717` | `#efe9de` / `#1f1b16` | `#eef0f5` / `#111827` |
| **Secondary text（Dark / Light）** | `#a1a1a6` / `#525252` | `#aaa398` / `#5e554a` | `#a3a9b8` / `#4b5565` |
| **Muted text（Dark / Light）** | `#85858b` / `#737373` | `#8a847a` / `#7b7266` | `#7a8296` / `#6b7487` |

### 嵌套圓角公式與 4px 網格
- **4px 基礎網格**：`4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128`（避免 `mt-[13px]` 等魔術數字）。
- **嵌套圓角公式**：`R_in = max(4px, R_out - Padding)`（例如外層卡片圓角 `16px`、Padding `8px`，內層圖片／子元件圓角設為 `8px`，確保同心一致）。
- **離線 11 領域設計知識庫查詢**：可透過 `python scripts/search.py "<關鍵字>" --domain color|typography|styles|ux` 離線檢索 `data/*.csv`。

> 參考來源：量化中性色階與圓角公式改編自 `unslop`（Damir Sokolovsky, CC BY 4.0）與 `ui-ux-pro-max`。
