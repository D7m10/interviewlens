# InterviewLens — design notes

The first UI looked generated: navy + neon cyan, glowing gradients, glass panels, emoji icons, rounded cards everywhere.
The redesign takes its cues from products that real teams use every day.

## What we took from real products

* **Ashby / Greenhouse / Lever (recruiting tools):** an off-white canvas with white work surfaces, near-black text and
  *one* brand accent used only for primary actions and the active state. Status is a small colored dot plus a word, never
  a big colored block.
* **Linear / Attio:** compact 13–14 px UI type, hairline 1 px borders instead of shadows, lists that read like an inbox
  (rows divided by lines, metadata in a quiet second line), tabs as an underline, not as filled pills.
* **Stripe / Vercel dashboards:** one clean table per object type with group headers, numbers in tabular figures, actions
  at the row end; charts with a light grid, one accent line and the reference line labelled in words.
* **Notion / Cal.com forms:** single column, numbered sections with a short title and hint on the side, labels above
  fields, the primary button alone at the bottom.
* **Metaview / interview-review pages:** video large on one side, the evidence list on the other, a thin precise timeline
  where the playhead is a 1 px line.

## The system (all tokens in `frontend/src/index.css`)

| Token | Value | Use |
|---|---|---|
| Canvas / surface | `#FAFAF9` / `#FFFFFF` | page / panels, inputs |
| Subtle / borders | `#F4F4F2` / `#E7E5E1`, `#D6D3CD` | group rows, hover / hairlines |
| Text | `#18181B` → `#83838B` | primary → secondary → faint |
| Accent (ink blue) | `#24408F` | primary button, active tab, links, chart line, playhead |
| Status | green `#2F855A`, amber `#C98A1A`, red `#C53030`, gray `#A1A1AA`, violet `#6D4BB5` | answered, partial / needs review, not answered, not detected / additional, no answer |
| Radius | 6–8 px | buttons, inputs, panels |
| Type | Inter (Latin, numbers) + IBM Plex Sans Arabic (Arabic), self-hosted | 22 px page title, 14 px section, 13–14 px body, tabular numbers |

Rules: no gradients, no glow, no glass blur, no emoji (Lucide line icons at 13–15 px), shadows only on floating layers
(dialog, toast, tooltip), at most one filled accent button per view, status as dot + word.
Components still use semantic class names (`ink-*` surfaces, `slate-*` text, `cyan-*` accent), so the whole UI is themed
from those tokens.

Screenshots: `docs/screenshots/before-*.png` and `after-*.png` (desktop, 1440 × 900). Mobile (390 px) was checked in a
real browser; headless Edge cannot render narrower than ~500 px, so no mobile PNGs were saved.
