# UniGreen

**Recycle · Earn · Grow.** UniGreen is the smart campus recycling and rewards system for UET Lahore. Students drop bottles, cans, paper and glass in campus bins, log them with a photo, earn **Green Points** and spend them at campus cafés. This brand guide records how UniGreen looks and talks, so the website, slides, posters and reports all feel like one product.

Made by Fizza Fatima, Charisma Angel and Irta Rehman (Software Engineering, 5th semester). The values come from the website's `static/theme.css` and the Figma file "UniGreen Screens".

![Kiko, UniGreen's mascot](../static/img/kiko.png)

## Brand idea

A campus that grows greener one bottle at a time. Every screen feels like a **night forest**: deep green ground, soft light glowing from behind, and glossy 3D leaves, seeds and sprouts. Green Points are the "light": anything a student earns or can act on glows mint.

- **Friendly, not preachy.** We cheer people on; we never scold.
- **Concrete.** "3 plastic bottles · +30 pts", not "you helped the planet".
- **Fair.** Points come only from verified entries, and the app says so.

## Kiko, the mascot

Kiko is a waving panda in a green recycling cape. Kiko greets people, explains what to do next and celebrates wins.

| Do | Don't |
| --- | --- |
| Show Kiko waving, beside a speech bubble | Stretch, recolour or crop Kiko |
| Use one Kiko per screen | Put Kiko on top of text or form fields |
| Let Kiko say short, warm lines: "Hi! I'm Kiko 👋", "Kiko will cheer!" | Use Kiko for errors or warnings |

Always write the name **Kiko** (not Pando or Koko).

## Voice and words

Short sentences, plain words, written for a 17-year-old student. Speak to the reader as "you".

| Say | Never say |
| --- | --- |
| Green Points | coins, tokens, credits |
| Log recycling | scan, check in |
| coupon code | voucher, promo |
| Admin / Student | moderator, user |
| Report a bin | complain |

**No QR codes anywhere.** Students pick the bin from a list or the bin map and add a photo as proof.

Example lines from the product:
- "Only 20 pts to a Free coffee."
- "Points are added after the Green Office checks your photo."
- "Every bottle grows your Green Points."

## Colour

The product is dark-first: one theme, **Forest**.

- **Ground:** `night` → `deep` as a 148° gradient behind every page. Big cards use `forest-mid` → `#1a3324`.
- **Glass:** cards, inputs and tables are `glass` with a 1px `glass-line` border and a blur behind. Never use solid white cards.
- **Text:** headings `cream`, body `text`, captions and table headers `label`.
- **Glow:** `mint` is the one highlight colour: links, the active menu item (with `glow-mint`), Green Points numbers.
- **Primary button:** a pill from `leaf-light` to `leaf`, with `ink-dark` text and `glow-button`.
- **Status:** `ok` (verified), `wait` (pending), `bad` (rejected or error), each as text on a 16% tint of itself. Always add the word too, never colour alone.
- **Events:** green events use `gold` on a soft gold tint.

All text pairs pass 4.5:1 on `night` and `deep`. `leaf` is too dark for text on the ground; use it only as a fill.

## Type

- **Display: Bricolage Grotesque** (700, 800), for headlines, page titles, big numbers and the logo word. Tight letter spacing (−1% to −2%).
- **Body: DM Sans** (400–700), for everything else.
- Both load from Google Fonts. The fallback is Segoe UI.

The sizes are in the Display and Text groups: hero 64/66, h1 40/44, h2 28/32, body 16/24, small 14/20, label 13/18 and button 16/20.

## Shape and space

- Everything is **soft and round**: inputs and menu items use `radius-sm`, cards `radius-lg`, hero cards `radius-xl`, and buttons, badges and tags `radius-pill`.
- Spacing comes from the `space-1` to `space-8` scale. Pages have `space-7` padding, cards in a row are `space-4` apart and dashboard rows `space-5` apart.
- Depth comes from **glow, not shadow**: `glow-mint` and `glow-button`. Only the floating form card uses `lift-card`.

## Logo

The logo is the glossy 3D **leaf** next to the word **UniGreen** in Bricolage Grotesque 700, in `cream`. The leaf is 36px tall next to a 24px word, with an 8–10px gap. Keep the leaf's soft green glow. On a light background the word turns `deep`.

## Imagery and icons

- **Illustrations:** glossy, soft-lit 3D objects (the leaf, the seed with a face, the sprout in soil, the recycling bag). Place them floating, slightly overlapping the wave panel.
- **The Green Point coin:** a glossy green disc with the leaf emblem and "GP". Use it next to point totals.
- **Icons:** thin line icons, 1.8px stroke, round caps and joins, at 20px, in `text`. They turn `mint` when active.
- **Shapes:** big soft waves in `wave` and `leaf`, and faint glowing dots.

## Components

| Component | How it looks |
| --- | --- |
| Primary button | Pill, `leaf-light` → `leaf`, `ink-dark` text, `glow-button`, 54px tall |
| Ghost button | Pill, `glass` fill, `glass-line` border, `cream` text |
| Input | 52px tall, `glass` fill, `glass-line` border, `radius-sm`; when focused, a 1.6px `mint-strong` border with `glow-mint` |
| Glass card | `glass`, `glass-line`, `radius-lg`, padding `space-6` |
| Sidebar item | Line icon + label, `radius-sm`; the active one has a `mint` tint, border and glow |
| Nav links (welcome page) | Pills; the section on screen glows `mint` |
| Status badge | Pill, a 16% tint of `ok`, `wait` or `bad`, with the word in that colour |
| Speech bubble | White, `radius-md` with a sharp bottom-left corner, Kiko's line in bold |

## Motion

The intro plays: splash → Kiko → 4 story screens → welcome. Scenes fade and slide (0.5–0.6s). Kiko waves gently, and the +30 coin pulses. Everything stops when the system's "reduce motion" setting is on.

## Files

- Colours, fonts, spacing and corners as data: [brand-tokens.json](brand-tokens.json)
- Pictures: `static/img/leaf.png` (logo), `static/img/kiko.png` (Kiko), `static/img/seed.png`, `static/img/sprout.png` and `static/img/bag.png`
- Online version: https://claude.ai/artifact/Ug64ChTDWaQ9D5VKWoiZg5
