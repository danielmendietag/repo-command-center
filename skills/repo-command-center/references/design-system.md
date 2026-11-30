# Design System Extraction

The report should look like it belongs to the project it describes. Read this
before filling the content file's `palette` (`palette.dark` and
`palette.light`; `content-schema.md` has the shape).

## Where to look

Search in this order and stop at the first source that yields a coherent
palette. Record which source you used in `palette.source` — it is shown in
the report footer.

| Stack | Look in |
|---|---|
| Flutter/Dart | `packages/themes/`, `lib/theme/`, `ColorScheme`, `ThemeData`, any `AppColors`/`Palette` class |
| Tailwind | `tailwind.config.*` → `theme.extend.colors`; also CSS `@theme` blocks |
| CSS/SCSS | `:root` custom properties, `_variables.scss`, `tokens.css` |
| Angular Material | `$theme` definitions, `mat.define-palette` calls |
| iOS native | `Assets.xcassets/*.colorset/Contents.json` |
| Android | `res/values/colors.xml`, `themes.xml` |
| Design tokens | `tokens.json`, Style Dictionary configs, Figma token exports |
| Brand assets | Logo SVG fill values, favicon, README badges — last resort |

```bash
grep -rn "primaryColor\|ColorScheme(\|const Color(0x" --include=*.dart | head -30
grep -rn "colors:" -A20 tailwind.config.* 2>/dev/null
grep -rn "^\s*--[a-z-]*:\s*#" --include=*.css --include=*.scss | head -30
find . -name "*.colorset" -o -name "colors.xml" | head
```

## Both themes are derived

The report ships with a light and a dark palette and a toggle between them.
Derive **both** from the repo — not one, with the other left at defaults.
Someone reading in a bright room deserves the same theming as someone reading
at night, and a default-looking light mode makes the whole thing look
half-finished.

Dark is the default because these are read for
long stretches, but the light palette is a first-class deliverable.

Map like this, for each theme:

- `--accent` ← the repo's primary brand color. This is the main borrowing and
  usually the one that makes the report feel native.
- `--bg`, `--panel`, `--panel2`, `--line` ← dark neutrals tinted a few
  percent toward the brand hue. A blue-branded app gets slightly blue-black
  panels; a green-branded one gets a hint of green. Subtle — this should
  register as atmosphere, not as color.
- `--ink`, `--ink2`, `--ink3` ← near-white to grey, adjusted only if contrast
  requires it.
- `--ok`, `--warn`, `--bad` ← **keep semantic red/amber/green**, even if the
  brand palette contains its own red or green. Retune their saturation toward
  the brand's feel, but a failing OWASP row must read as danger regardless of
  what the brand thinks red means.

### Light theme specifics

The light palette is not the dark one inverted:

- `--bg` near-white, `--panel` a faint tint of the brand hue, `--panel2` one
  step deeper. Avoid pure `#fff` panels on a `#fff` background — the borders
  do all the work and the layout goes flat.
- `--accent` usually needs **darkening** by 15–30% from the brand color, the
  opposite of the dark-theme adjustment. A brand color tuned for a white
  button is far too light as text on white.
- `--ok`/`--warn`/`--bad` need their own light-theme values. Dark-theme green
  `#3fb950` fails against white; `#1a7f37` passes.
- Diff backgrounds (`--add`, `--del`) drop to ~10% opacity; at dark-theme
  strength they overwhelm the text in light mode.

## Contrast is non-negotiable, in both themes

Every foreground/background pair must clear **4.5:1** for body text and
**3:1** for large text and UI borders — checked separately for each theme.
A palette that passes dark and fails light has failed.

Do not eyeball it: `scripts/rcc_check.py` computes the ratio for every text
colour on every surface in both themes and fails the run below 4.5:1. It does
not measure the 3:1 pairs, so those stay yours to check.

Brand colors are chosen for buttons, not body text, and often fail badly in
one theme or the other. If a brand color cannot be made to work in a theme,
keep that theme's default accent and note it in `palette.source`. A report nobody
can read is worse than a generic-looking one.

## When there's no design system

Plenty of repos have none — APIs, libraries, infra. Do not invent one. Use the
shell's defaults (omit `palette`) and say "no design system detected" in the
limitations. Do not
reach for the language's logo colors (Go cyan, Rust orange); it reads as a
gimmick and tells the reader nothing.

## Record what you did

In `palette.source`: which file the palette came from, and whether any color was
adjusted for contrast. Someone will ask why the report is teal, and the answer
should be in the report.
