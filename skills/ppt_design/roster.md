# Style roster

Entries for the ppt_design skill. `SKILL.md` holds the pick-one-and-commit rule; this file holds the systems themselves.

- Treat each entry as a complete design system: a deck built in a style uses its background, palette, typefaces, scale, dividers, chart treatment, and image treatment together, and obeys its forbids list.

- Write palette values as six-digit hex without a leading hash in PptxGenJS, and with the hash in CSS.

## Entries

### Editorial

- Set the background to warm paper F7F3EC, the surface tint to EFE6D8, the ink to 211D16, muted text to 6E6353, and the single accent to oxblood 7A1F1F.

- Set headlines in Playfair Display, falling back to Libre Caslon Text, then to Cambria for PPTX. Set body text in Source Serif 4, falling back to Georgia with slack, then to Cambria for PPTX. Set kickers and labels in a letterspaced uppercase sans, Inter or Arial.

- Build the type scale on a 1.333 ratio from a 17 pt or 28 px base. Let headlines run 34 to 48 pt in PPTX and 64 to 96 px in HTML.

- Divide zones with full-width hairline rules at 0.75 pt in the muted tone. Use rules as structure between the header zone and the body, never as a short underline beneath a title.

- Style charts as thin ink lines with no area fills, no gridlines except a single baseline, and direct labels at the line ends.

- Treat images as editorial photography with a warm consistent grade, set in straight-edged frames with a caption in small italic serif beneath.

- Forbid sans-serif headlines, cool gray or blue tones, drop shadows, rounded corners, and more than one accent color.

### Swiss Grid

- Set the background to white FFFFFF, the ink to 111111, muted text to 6B6B6B, a light surface to F2F2F2, and the single accent to Swiss red E30613.

- Set all type in Helvetica Neue, falling back to Inter, then to Arial. Use one family only, with weight and size carrying the hierarchy.

- Build the type scale on a 1.5 ratio from a 16 pt or 26 px base. Let headlines run oversized at 44 to 66 pt in PPTX and 88 to 130 px in HTML, flush left with tight leading.

- Lay out on a strict multi-column grid with visible discipline. Align every element to the grid, set text ragged right, and use generous empty columns as part of the composition.

- Divide with full-width black rules at 1.5 to 2.25 pt, or with whitespace alone. Never use hairlines, boxes with thin borders, or centered dividers.

- Style charts as flat bars and lines in black and the accent only, with no gridlines, no legend for two series or fewer, and labels set directly on the marks.

- Treat images as unadorned rectangles cropped hard to the grid. Use black and white photography unless the subject demands color.

- Forbid centered text, rounded corners, shadows, gradients, serif type, and any second accent color.

### Dark Technical

- Set the background to 0C1116, the surface to 151C24, the border tone to 2A3542, the main text to E8EEF4, muted text to 8B98A5, and one accent chosen per deck, either signal cyan 22C3E6 or terminal green 3FB96F.

- Set headlines in Inter or Space Grotesk, falling back to Arial. Set body text in Inter, falling back to Calibri or Arial. Set labels, code, and data in JetBrains Mono, falling back to Consolas with slack, then to Courier New.

- Build the type scale on a 1.25 ratio from a 16 pt or 26 px base, and break it deliberately for hero numbers at 72 to 110 pt in PPTX and 140 to 200 px in HTML.

- Commit to dark on every slide including the title and closing slides. Never sandwich a light content section into a dark deck.

- Divide with 1 px borders in the border tone and with surface contrast. Never use drop shadows to separate elements on dark.

- Style charts as thin bright lines on the dark background, with gridlines in the border tone at low visibility, direct labels, and the accent reserved for the focal series.

- Treat images as screenshots and diagrams on the surface tone, framed by the border tone. Build diagrams as line-art SVG in text and accent colors.

- Forbid light slides, purple or blue gradient glows, neon effects on more than the focal element, and light text below the muted tone for body copy.

### Brutalist Raw

- Set the background to F2F0EA or white FFFFFF, the ink to 000000, muted text to 4A4A4A, and the single accent to safety orange FF4D00.

- Set headlines in Archivo Black or Space Grotesk ExtraBold, falling back to Arial Black with slack. Set body text in Archivo or Space Grotesk, falling back to Arial. Set labels in a mono, Space Mono or Courier New, uppercase.

- Build the type scale on a 1.618 ratio from a 16 pt or 26 px base. Let headlines run 48 to 80 pt in PPTX and 96 to 150 px in HTML, uppercase, with tight leading.

- Frame content blocks with solid black borders at 2 to 3 px and hard offset shadows in black or the accent. Use no rounded corners anywhere.

- Divide with thick black rules at 3 pt or with full-bleed blocks of the accent. Expose the grid instead of hiding it.

- Style charts as heavy black bars with the focal bar in the accent, thick axes, and big direct labels. Avoid line charts with thin strokes.

- Treat images as raw, uncropped-feeling photography or coarse halftone, set flush inside black frames. Never apply soft filters or rounded masks.

- Forbid pastels, thin type weights, centered layouts, subtle gray hairlines, and any decoration that reads as polish for its own sake.

### Bauhaus Geometric

- Set the background to warm white F4F1EA, the ink to 161513, and the palette to exactly three primaries, red D22630, blue 1D4F9C, and yellow F2A900, used as flat shapes.

- Set headlines in Poppins or Josefin Sans SemiBold, falling back to Century Gothic for PPTX. Set body text in Poppins or Work Sans, falling back to Century Gothic or Calibri.

- Build the type scale on a 1.414 ratio from a 16 pt or 26 px base. Keep headlines geometric and compact at 36 to 54 pt in PPTX and 72 to 108 px in HTML.

- Compose with the primary shapes themselves. Use circles, semicircles, triangles, and bars in the three primaries as the composition and the divider system, placed on the grid.

- Style charts in the three primaries only, as flat bars, columns, and pie or donut forms with direct labels and no gridlines.

- Treat images sparingly. Prefer shape compositions and flat illustration in the primaries over photography, and duotone any photo into ink plus one primary.

- Forbid gradients, shadows, rounded organic forms, photography-led slides, and any color outside the three primaries plus ink and background.

### Retro Print

- Set the background to cream paper F3EAD8, the ink to 2B2118, muted text to 7A6A55, and two accents chosen per deck from rust C4502B, mustard D9A441, olive 6B7248, and faded teal 3E6B6F.

- Set headlines in Zilla Slab or Rokkitt, falling back to Bookman Old Style or Century Schoolbook for PPTX. Set body text in the same slab family at regular weight, falling back to Century Schoolbook.

- Build the type scale on a 1.25 ratio from a 17 pt or 28 px base. Keep headlines at 32 to 44 pt in PPTX and 60 to 88 px in HTML.

- Divide with double rules or single rules at 1.5 pt in ink, and frame plates with ink borders. A subtle paper grain or halftone texture is permitted as the one surface treatment.

- Style charts as ink line work and flat rust or mustard bars, with hand-labeled direct annotations and no digital-looking gradients or glows.

- Treat images with a halftone or duotone print treatment in ink plus one accent. Never place glossy full-color stock photography.

- Forbid pure white backgrounds, neon or saturated digital colors, sans-serif body text, and clean vector icon sets.

### Ma Minimal

- Set the background to white FFFFFF or bone F7F6F2, the ink to 1A1A1A, muted text to 8A867E, and one accent chosen per deck, either vermillion C73E2C or indigo 2A4D69.

- Set all type in Inter Light or Helvetica Neue Light, falling back to Calibri for PPTX. Use weights of 600 or below only, and let space and placement carry the hierarchy.

- Build the type scale on a 1.2 ratio from a 16 pt or 26 px base, then break it once per slide for a single large element. Keep most text small and quiet.

- Raise the whitespace floor to 50 percent for this style. Place content asymmetrically, low or to one side, and leave the rest of the slide deliberately empty.

- Use no dividers by default. Separate by distance alone, and allow at most one hairline in the muted tone when structure truly needs it.

- Style charts as a single thin ink line or a few ink bars with one accent mark, minimal labels, and no axes decoration.

- Treat one image as the slide when an image appears, set large with wide empty margins around it. Never build galleries or multi-image grids.

- Forbid cards, boxes, borders around content, multiple accents, bold display type, and any urge to fill the empty space.

### Consulting Dense

- Set the background to white FFFFFF, the ink to 1A1A1A, muted text to 5A6573, the primary to deep navy 1F3864, and one accent chosen per deck, either teal 0E7C7B or burgundy 8A1538.

- Set all type in Arial for PPTX or Inter for HTML, in one family throughout. Use bold for the action title and inline lead-ins only.

- Build the type scale on a 1.2 ratio from a 14 pt or 22 px base under the dense profile. Keep action titles at 24 to 30 pt in PPTX and 44 to 56 px in HTML so the full sentence fits on two lines.

- Lay out exhibit-first. Give the chart or table the left 60 percent of the slide and a narrow takeaway rail on the right, and put the source line at the bottom of every data slide.

- Divide with a single hairline under the action title zone in the muted tone and with whitespace elsewhere. Use no other decoration.

- Style charts in the primary plus grays, with the focal series in the accent, labeled axes with units, data labels on the marks, and the key finding annotated on the chart itself.

- Treat images as evidence only. Use diagrams and charts built in the palette, and keep photography out unless the subject is the photo.

- Forbid serif type, decorative imagery, more than two chart colors plus gray, unlabeled axes, and any slide whose title is a topic label instead of a sentence.

### Monochrome Accent

- Set the background to white FFFFFF or near-black 141414 for a dark variant, and build the whole deck on a gray ramp of FFFFFF, E8E8E8, 8A8A8A, 3A3A3A, and 1A1A1A. Add exactly one accent, with signal red E30613 as the default.

- Set all type in one family chosen per deck, such as Inter, Archivo, or Helvetica Neue, with Arial as the PPTX fallback. Never pair two families in this style.

- Build the type scale on a 1.414 ratio from a 16 pt or 26 px base, and let scale and gray value do the work that color does in other styles.

- Use the accent at most three times per slide, and only on the focal element, the key number, or the focal chart series. Everything else stays in the gray ramp.

- Divide with gray rules whose weight varies by zone, from hairline in E8E8E8 to 2 pt in 1A1A1A. Never divide with the accent.

- Style charts entirely in grays with the focal series in the accent, direct labels, and no legend for two series or fewer.

- Treat all photography as grayscale. Never place a color photograph in this style.

- Forbid a second accent, tinted or colored backgrounds, color imagery, and accent use on body text or bullets.

### Duotone Photographic

- Set the system on two tones chosen per deck, one shadow tone and one highlight tone. Use deep teal 0F3B3A with warm sand E8DCC8, or ink navy 14213D with paper F2E9DC, as the starting pairs.

- Map every photograph to the two tones before placing it. Set text in the highlight tone or white, and set any solid slide in the shadow tone.

- Set headlines in a bold condensed sans, Oswald or Archivo Narrow, falling back to Arial Narrow for PPTX. Set the small amount of body text in the same family at regular weight or in Inter.

- Build the type scale on a 1.5 ratio from a 16 pt or 26 px base. Let the headline run 48 to 72 pt in PPTX and 96 to 140 px in HTML over or beside the image.

- Cap text hard in this style. Run the title plus at most one support line per slide, and let the photograph carry the message.

- Place text only on calm areas of the image. Add a scrim of the shadow tone at 40 to 60 percent opacity where the image is busy, and never set text over faces or detail.

- Style charts rarely and simply, as highlight-tone lines or bars on the shadow tone, matching the photograph treatment.

- Forbid untreated color photographs, more than two image treatments in a deck, text blocks longer than two lines, and any palette color outside the two tones plus white.

### Meta Clean

- Suits consumer technology product briefings for partner and internal audiences who need friendly clarity at platform scale.

- Set the background to white FFFFFF, the surface to F0F2F5, the ink to 1C1E21, muted text to 65676B, the divider tone to CED0D4, and the single primary accent to Meta blue 0064D1. Add a blue tint surface E7F3FF for the one focal area that needs it. Reserve three app identity colors for app identification only, always paired with the app name in text: Facebook blue 1877F2, WhatsApp teal green 128C7E, and Instagram magenta C13584.

- Set headlines and body text in Optimistic, falling back to Helvetica Neue, then to Arial for PPTX. Use one family only, with weight and size carrying the hierarchy.

- Build the type scale on a 1.25 ratio from a 16 pt or 26 px base. Let headlines run 32 to 44 pt in PPTX and 60 to 88 px in HTML.

- Divide zones with one full-width hairline rule at 1 pt in the divider tone between the header zone and the body. Use whitespace elsewhere. Never use a short rule under a title.

- Style charts as flat bars or lines in Meta blue and the gray ramp of ink, muted, divider, and surface only, with no gridlines except a single baseline, direct labels on the marks, values shown on the marks, and every bar chart starting at zero.

- Treat images as natural-color photography of people using the product, set in straight-edged rectangles with no overlay, no scrim, and no gradient. Use at most one image per slide.

- Forbid gradient fills of any kind, including the Meta AI gradient ring rendered as a gradient, dark slides sandwiched into the light deck, app identity colors used as decoration or as body text, rounded-corner card stacks, icon rows or icon grids, and any second primary accent beyond Meta blue.

- Assign the standard density profile, with no tightening of the shared limits.


## Adding a style to the roster

- Add a style only as a complete entry. An entry that cannot be specified concretely stays out of the roster until it can.

- Require every entry to contain all of the following before it may be used on a real deck.

  - A name and a one-line statement of the material and audience it suits.
  - Background and surface colors, ink and muted text colors, and the accent rule, all as hex values with their roles named.
  - A headline typeface and a body typeface, each with a fallback chain that ends in a PPTX-safe font.
  - A type-scale ratio, a base size for PPTX and HTML, and the headline size range.
  - A divider and rule treatment, stated as weights and colors.
  - A chart styling rule covering series colors, gridlines, and labels.
  - An image treatment rule.
  - A forbids list of at least three anti-patterns specific to the style.
  - A density profile assignment, standard or dense, with any tightening of the shared limits stated.

- Append the new entry as its own subsection at the end of the roster, written in the same form as the existing entries. Never edit the workflow, density, layout, or QA sections to accommodate a new style.

- Trial the new style before real use. Build a three-slide test deck in it, run the full QA in this skill including thumbnail inspection, and keep the entry only if the trial passes without exceptions.

- Remove or repair an entry that repeatedly fails QA. A style that cannot hold its own rules in practice is a liability, not an option.

