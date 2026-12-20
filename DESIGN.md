# Design System — Monochrome Edition

## Color Palette

| Token | Hex | Usage |
| :--- | :--- | :--- |
| Background Canvas | `#FAFAFA` | Hero, Heatmap, and Stats cards |
| Project Card Surface | `#F8F9FA` | Featured project cards |
| Subtle Border | `#E4E4E7` | Card outlines and metric dividers |
| Primary Ink | `#111111` | Headings, peak bar, primary category card |
| Charcoal | `#27272A` / `#3F3F46` | ASCII portrait, regular bars, secondary category card |
| Muted Text | `#52525B` | Descriptions and italic accents |
| Secondary Text | `#71717A` | Eyebrows, locations, axis labels |

### Heatmap Scale (5 Levels)

- Level 0 (Empty): `#F4F4F5`
- Level 1 (Low): `#D4D4D8`
- Level 2 (Medium): `#A1A1AA`
- Level 3 (High): `#52525B`
- Level 4 (Max): `#18181B`

## Typography

- **Display / Italic Accent:** `Instrument Serif` (embedded as Base64 TTF inside SVG `<style>`).
- **UI / Body:** System Sans-serif (`Inter`, `Segoe UI`, `Arial`, `sans-serif`).
- **ASCII Portrait:** Monospace (`JetBrains Mono`, `Courier New`, `monospace`).

## Layout Grid

- Full-width cards (`900px` viewBox): `hero.svg`, `heatmap.svg`, `stats.svg`.
- 3-column Bento Row (`288px` viewBox, `width="32%"` in Markdown): Category cards and Featured Project cards.
- Two output modes: animated (`*.svg`) for `README.md` and static (`*-static.svg`) for `STATIC.md`.
