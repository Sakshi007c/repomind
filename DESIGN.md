---
name: RepoMind
description: A team's engineering notebook that checks its own references.
colors:
  paper: "#e9f0e4"
  paper-raised: "#f5f8f2"
  paper-sunk: "#dde7d6"
  paper-field: "#fbfcf9"
  grid-line: "#cddbc6"
  line: "#c3d3bb"
  line-strong: "#93ab89"
  ink: "#1b2820"
  ink-soft: "#33463a"
  ink-muted: "#526457"
  pine: "#2d5537"
  pine-deep: "#21412a"
  pine-tint: "#d3e3cc"
  margin: "#c63a2c"
  margin-ink: "#a12d21"
  margin-tint: "#f6dcd6"
  stamp: "#1f4c9c"
  stamp-tint: "#dbe4f3"
  caution: "#7c5200"
  caution-tint: "#f2e4bf"
typography:
  display:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "4.25rem"
    fontWeight: 800
    lineHeight: 0.95
    letterSpacing: "-0.01em"
    fontVariation: "\"wdth\" 72"
  headline:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "2.25rem"
    fontWeight: 800
    lineHeight: 1
    fontVariation: "\"wdth\" 72"
  title:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.5
    fontVariation: "\"wdth\" 86"
  margin-mark:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 800
    lineHeight: 1.33
    fontVariation: "\"wdth\" 72"
  body:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.55
  body-lead:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.625
  label:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.43
  badge:
    fontFamily: "Archivo Variable, ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.67
  mono:
    fontFamily: "JetBrains Mono Variable, ui-monospace, SFMono-Regular, Menlo, monospace"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.625
rounded:
  sm: "2px"
  DEFAULT: "4px"
  full: "9999px"
spacing:
  grid: "20px"
  gutter: "20px"
  gutter-wide: "32px"
  margin-column: "8.5rem"
  header-height: "48px"
  container: "72rem"
components:
  button-primary:
    backgroundColor: "{colors.pine}"
    textColor: "{colors.paper-raised}"
    typography: "{typography.label}"
    rounded: "{rounded.DEFAULT}"
    padding: "0 16px"
    height: "40px"
  button-primary-hover:
    backgroundColor: "{colors.pine-deep}"
    textColor: "{colors.paper-raised}"
  button-secondary:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.DEFAULT}"
    padding: "0 16px"
    height: "40px"
  button-secondary-hover:
    backgroundColor: "{colors.paper-field}"
  button-ghost:
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.DEFAULT}"
    padding: "0 16px"
    height: "40px"
  button-ghost-hover:
    backgroundColor: "{colors.paper-sunk}"
    textColor: "{colors.ink}"
  button-danger:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.margin-ink}"
    rounded: "{rounded.DEFAULT}"
    padding: "0 16px"
    height: "40px"
  button-danger-hover:
    backgroundColor: "{colors.margin-tint}"
  input-field:
    backgroundColor: "{colors.paper-field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.DEFAULT}"
    padding: "0 12px"
    height: "40px"
  header-strip:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "{spacing.header-height}"
  header-cell-primary:
    backgroundColor: "{colors.pine}"
    textColor: "{colors.paper-raised}"
    typography: "{typography.label}"
    padding: "0 16px"
  header-cell-active:
    backgroundColor: "{colors.pine-tint}"
    textColor: "{colors.ink}"
  pad-entry:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.DEFAULT}"
    padding: "14px 20px"
  code-block:
    backgroundColor: "{colors.paper-sunk}"
    textColor: "{colors.ink}"
    typography: "{typography.mono}"
    rounded: "{rounded.DEFAULT}"
    padding: "12px"
  citation-chip-verified:
    backgroundColor: "{colors.stamp-tint}"
    textColor: "{colors.stamp}"
    rounded: "{rounded.sm}"
    padding: "1px 4px"
  citation-chip-unverified:
    backgroundColor: "{colors.caution-tint}"
    textColor: "{colors.caution}"
    rounded: "{rounded.sm}"
    padding: "1px 4px"
  citation-chip-hallucinated:
    backgroundColor: "{colors.margin-tint}"
    textColor: "{colors.margin-ink}"
    rounded: "{rounded.sm}"
    padding: "1px 4px"
  witness-stamp-verified:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.stamp}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "2px 6px"
  witness-stamp-hallucinated:
    backgroundColor: "{colors.paper-raised}"
    textColor: "{colors.margin-ink}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "2px 6px"
  badge-ready:
    backgroundColor: "{colors.pine-tint}"
    textColor: "{colors.pine-deep}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "1px 6px"
  badge-neutral:
    backgroundColor: "{colors.paper-sunk}"
    textColor: "{colors.ink-soft}"
    typography: "{typography.badge}"
    rounded: "{rounded.sm}"
    padding: "1px 6px"
  tab-active:
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    padding: "10px 14px"
---

# Design System: RepoMind

## Overview

**Creative North Star: "The Engineering Computation Pad"**

Every screen is a sheet torn from a green engineering computation pad. Pale pad-green paper carries a faint 5 mm grid; graphite-green ink does the writing; a single red margin rule runs down the left of the content; and the header is a printed strip of ruled field cells, the way a pad prints its Name / Date / Project boxes. The answer to a question is an entry on that pad: a condensed "A." sits left of the margin rule, the prose sits right of it, and every citation is witnessed in the margin column by a small rubber stamp that says whether the reference was checked against the source.

The world is dense, ruled and quiet. Structure comes from 1 px rules and the grid, not from shadows, gradients or glows. Colour is functional bookkeeping: pine is the pad's printed green and the house's action colour; margin red is the rule and the language of failure; stamp blue appears only where a citation has been verified, so blue on screen always means "checked". Typography is one variable family, Archivo, stretched narrow and heavy for printed headings and left at normal width for writing; JetBrains Mono appears only where the text is literally code, a path, a line range or a token.

Rejected outright: the dark navy SaaS hero with a centred headline over three icon cards.

**Key Characteristics:**
- Pale pad-green paper with a 20 px (5 mm) SVG grid behind every shell (landing, auth, app).
- One red margin rule at the content's left edge; marginal marks (Q., A., step terms, witness stamps) live left of it.
- A printed header strip of ruled field cells, never a floating nav bar.
- Archivo at 72% width and weight 800 for headings; Archivo at normal width for everything else; mono only for code-shaped text.
- 4 px corners, 1 px rules, flat surfaces at rest.
- Verification is colour-coded by a fixed triad: stamp blue verified, caution amber unverified, margin red hallucinated.

## Colors

A green-paper palette with three ink accents, each assigned one job.

### Primary
- **Pad Pine** (`pine`): the pad's printed green. Primary buttons, the filled "Sign in" header cell, the wordmark, marginal Q./A. marks and step terms, active-tab underline, indexing progress fill, focus outline and text caret.
- **Deep Pine** (`pine-deep`): hover and active state of pine fills; text on pine-tint surfaces (info notices, ready badges, MCP tool names).
- **Pine Wash** (`pine-tint`): info notices, the indexing status band, the active header cell, ready badges, and text selection.

### Secondary
- **Margin Red** (`margin`): the margin rule itself (drawn at 70% opacity), hallucinated witness-stamp borders, error-toast borders, and the 0% end of the verified meter. Not for body text.
- **Margin Ink** (`margin-ink`): readable red for text: hallucinated citation paths (struck through), error notices, danger-button labels.
- **Margin Wash** (`margin-tint`): error notice and hallucinated-chip fills; danger-button hover.

### Tertiary
- **Stamp Blue** (`stamp`): verified, and nothing else. Verified citation chips, verified witness stamps, a 100% verified meter, "100% verified" in question history.
- **Stamp Wash** (`stamp-tint`): fill behind verified citation chips.
- **Caution Amber** (`caution`) and **Caution Wash** (`caution-tint`): the unverified middle state (file exists, range unchecked), partial verified ratios, and the "no grounded citations" badge.

### Neutral
- **Pad Sheet** (`paper`): page background under the grid; answer footers and the site footer.
- **Raised Leaf** (`paper-raised`): entries, panels, the header strip, witness-stamp grounds, toasts.
- **Sunk Well** (`paper-sunk`): code blocks, mono tags, skeleton rows, ghost hover, neutral badges, disabled fields.
- **Field White** (`paper-field`): form inputs and secondary-button hover; the brightest surface, reserved for places you write.
- **Grid Green** (`grid-line`): the 1 px stroke of the 20 px pad-grid tile only.
- **Hairline** (`line`): rules between rows, panel borders, section underlines.
- **Control Rule** (`line-strong`): control borders (inputs, secondary buttons, tab baseline, dashed empty states), scrollbar thumb.
- **Graphite Ink** (`ink`): primary text and headings. At 60% opacity it rules the header strip's cells; at 30% it draws the second header rule.
- **Soft Ink** (`ink-soft`): secondary prose and field labels.
- **Muted Ink** (`ink-muted`): metadata, placeholders, inactive tabs, helper text.

### Named Rules
**The Stamp Means Checked Rule.** Stamp blue is reserved for verified citations. A ready repository reads in pine, links read in pine or ink, and no decorative element is ever blue. If blue appears, a reference was checked against source.

**The Three Witnesses Rule.** Citation state always uses the same triad in the same order of trust: stamp blue verified, caution amber unverified, margin red hallucinated (with strike-through). Never swap a hue between these states.

**The One Margin Rule.** There is one red vertical rule per sheet. Red elsewhere means failure.

## Typography

**Display Font:** Archivo Variable, width axis 72% (with ui-sans-serif, system-ui)
**Body Font:** Archivo Variable at normal width (with ui-sans-serif, system-ui)
**Label/Mono Font:** JetBrains Mono Variable (with ui-monospace, SFMono-Regular, Menlo)

**Character:** One grotesque doing two jobs: squeezed and heavy, it is the pad's printed header lettering; at normal width it is the engineer's handwriting. The mono is a measuring instrument, used only where text is literally code.

### Hierarchy
- **Display** (800, 72% width, 2.75rem mobile / 3.75rem at sm / 4.25rem at lg, line-height 0.95, -0.01em): the landing headline only, capped at 19ch.
- **Headline** (800, 72% width, 2.25rem, rising to 3rem on landing sections at sm, line-height 1): page titles (Repositories, repo name, Sign in) and landing section heads.
- **Title** (700, 86% width, 1rem): in-app section titles, sitting on a 1 px hairline underline.
- **Margin mark** (800, 72% width, 1.5rem, pine): the Q. and A. marks left of the margin rule; landing step terms use the same voice at 1.25rem and 86% width.
- **Body** (400, 15px, line-height 1.55): app prose; answers run at 72ch max, landing prose at 60 to 65ch.
- **Body lead** (400, 1.125rem, relaxed): the one sentence under the landing headline.
- **Label** (600, 0.875rem): buttons, header cells, tabs, field labels (field labels at 500 in soft ink).
- **Badge** (600 to 700, 0.75rem): badges and witness stamps.
- **Mono** (400, 13px, line-height 1.625): code blocks, citation paths, MCP tool names, URL inputs; 0.75rem for tags and snippets; inline chips at 0.8 to 0.85em of surrounding text.

### Named Rules
**The Printed Header Rule.** Headings are set condensed (`font-stretch` 72% or 86%) and heavy. Never set a heading at normal width, and never set body prose condensed.

**The Instrument Rule.** JetBrains Mono is for paths, line ranges, code, tokens and commands only. Prose, labels and numbers stay in Archivo; numbers in metadata use tabular figures.

## Layout

The pad is a single centred sheet, 72rem wide, with a 20px gutter on mobile and 32px from 640px up. The whole shell (landing, auth, app) sits on the 20px pad-grid tile.

The red margin rule is drawn absolutely at the content's left edge: 16px in on mobile, 24px from 640px; on the landing page at 1024px and up it moves to align with an 8.5rem margin column. Content is padded to clear it (36px left on mobile, 48px from 640px in the app shell).

The landing page and the citation list use a two-column pad row: an 8.5rem right-aligned margin cell for marks and stamps, a 2rem gap, then the body. Below 1024px (landing) or 640px (citations) the margin cell collapses and its mark stacks above the body. The answer entry carries its own internal margin column: 2.75rem on mobile, 4rem from 640px.

The header strip is 48px tall, inset 16px from the top, ruled twice (the 1 px cell border, then a 1 px rule at 30% ink 3px below). Cells hide progressively on small screens; the primary cell never hides.

Rhythm is 4px-based: 8 to 12px inside rows, 24 to 32px between blocks in the app, 56 to 80px between landing sections, each landing section opened by a hairline rule.

### Named Rules
**The Left-Of-The-Rule Rule.** Only marks live left of the margin rule: Q./A., step terms, witness stamps. Never put prose, buttons or images there.

## Elevation & Depth

Flat by default. Depth is conveyed by surface tone (sunk well, pad sheet, raised leaf, field white, in ascending brightness) and by 1 px rules, never by shadow on a resting surface. The only shadow in the system belongs to toasts, which float over the sheet.

### Shadow Vocabulary
- **Floating slip** (`box-shadow: 0 6px 18px -6px rgba(27,40,32,0.28)`): toasts only, the one layer that sits above the page.

### Named Rules
**The Flat Sheet Rule.** Resting surfaces are flat: no shadows, no gradients, no glows. If it is on the page, a rule or a tone separates it; only what floats over the page casts a shadow.

## Shapes

Square-ish and ruled. Panels, buttons, inputs and code blocks use a 4px corner; badges, chips, witness stamps, mono tags and the header strip use 2px; only the verified meter and the indexing progress bar are fully round. Borders are 1px throughout, with two deliberate exceptions: witness stamps use a 1.5px border to read as an inked impression, and the active tab is marked by a 2px pine underline. Empty states use a dashed control-rule border, as an unfilled box on the pad.

## Components

### Buttons
Printed, firm and compact.
- **Shape:** gently squared (4px), 40px tall (`md`) or 32px (`sm`); the landing URL action is 48px.
- **Primary:** pine fill, raised-leaf text, semibold label, 16px horizontal padding.
- **Hover / Focus:** hover deepens to pine-deep with a 150ms colour transition; keyboard focus is a 2px pine outline offset 2px. Disabled drops pine to 45% opacity.
- **Secondary:** raised-leaf ground, control-rule border, ink text; hover brightens to field white with a muted-ink border.
- **Ghost:** no ground, soft ink; hover fills with sunk well.
- **Danger:** secondary shape with margin-ink text; hover fills with margin wash and a margin-red border.

### Chips
- **Citation chips:** inline mono at 0.8 to 0.85em, 2px corner, 1px border at 40% of the state colour on that state's wash. Verified is stamp, unverified is caution, hallucinated is margin with strike-through, unmatched is neutral sunk well.
- **Memory refs:** inline Archivo semibold with a notebook icon, 25% ink border on raised leaf, so they never read as file citations.
- **Badges:** 0.75rem semibold, 2px corner, 1px border at 35 to 40% of the tone on its wash. Ready repositories use pine wash with deep pine text; in-progress statuses are neutral; failed is margin.

### Cards / Containers
- **Corner Style:** 4px.
- **Background:** raised leaf on the gridded sheet.
- **Shadow Strategy:** none (see The Flat Sheet Rule).
- **Border:** 1px hairline.
- **Internal Padding:** 12 to 20px; list rows 12px by 10px.
- A panel is one entry on the pad: never nest one inside another.

### Inputs / Fields
- **Style:** field white, 1px control-rule border, 4px corner, 40px tall, 12px horizontal padding, 15px text, muted-ink placeholder. URL fields set their value in mono.
- **Focus:** border turns pine with a 2px pine ring at 25% opacity.
- **Hover:** border darkens to muted ink.
- **Disabled:** sunk-well fill, muted text.
- **Labels:** 0.875rem, weight 500, soft ink, 6px above the field.

### Navigation
- **Printed header strip:** a 48px raised-leaf strip with a 1px border at 60% ink and a 2px corner, split into field cells by 60% ink vertical rules. The wordmark cell leads (pine, condensed 800 at 22px); an empty flexible cell follows; link cells sit at the right in semibold 0.875rem ink with sunk-well hover. The current route's cell fills with pine wash. The primary action cell is filled pine with raised-leaf text. A second hairline at 30% ink runs 3px below. No captions or labels sit above the cells.
- **Repo tabs:** semibold 0.875rem, muted ink, over a control-rule baseline; the active tab takes ink text and a 2px pine underline; icons hide below 640px and the row scrolls horizontally.

### Pad Entry (signature)
The answer is a numbered pad page: a raised-leaf panel split by a vertical margin rule (margin red at 70%) into a narrow column holding a condensed pine "A." and the answer body. Its footer, on the pad sheet tone, carries the verified meter (a 128px by 6px rounded track filled stamp at 100%, caution when partial, margin at zero), provider and latency. The question composer mirrors it with a "Q." column.

### Witness Stamp (signature)
Each citation is witnessed in the margin column by a small stamp: 1.5px border in the state colour, raised-leaf ground, 0.75rem bold label with a shield icon. On the landing page stamps land with a 420ms `cubic-bezier(0.16, 1, 0.3, 1)` animation that settles from 118% scale and -4 degrees rotation at 35% opacity, staggered 150, 330 and 510ms, and only under `prefers-reduced-motion: no-preference`.

### Signed Memory
A memory is a raised-leaf entry signed in its footer by who wrote it: a person or agent icon with "person · dashboard" or "agent · mcp" in 0.75rem muted ink.

## Do's and Don'ts

### Do:
- **Do** put every shell on the pad grid (20px tile, grid-green stroke) with one red margin rule at the content's left edge.
- **Do** keep stamp blue for verified citations only; ready repositories use the pine wash badge.
- **Do** show citation state with the full triad (stamp, caution, margin with strike-through) wherever a citation appears.
- **Do** set headings in Archivo at 72% width and weight 800 (section titles at 86% and 700).
- **Do** use 1px rules and surface tone to separate content, with 4px corners on panels and controls and 2px on chips and stamps.
- **Do** build navigation as field cells inside the printed header strip, with the primary action as the filled pine cell.
- **Do** gate decorative motion (the stamp landing) behind reduced-motion preferences; state transitions stay at 150ms colour fades.

### Don't:
- **Don't** use stamp blue for links, ready states, info notices or decoration.
- **Don't** add gradients, glows, or shadows to resting surfaces; only toasts float.
- **Don't** nest a panel inside another panel.
- **Don't** set prose, labels or numbers in JetBrains Mono.
- **Don't** place anything but marks (Q./A., step terms, witness stamps) left of the margin rule.
- **Don't** add captions, kickers or eyebrows above headings or header cells.
- **Don't** draw a second red vertical rule on a sheet; red elsewhere means failure.
