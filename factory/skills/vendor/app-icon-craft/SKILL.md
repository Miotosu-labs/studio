---
name: app-icon-craft
description: How to design a professional iOS, iPadOS or tvOS app icon in this factory — Apple's Human Interface Guidelines for app icons, the vector + Icon Composer workflow, the quality bar and how to check it with nf-mac icon. Use with logo-designer (process) and compose-app-icon (.icon packages) whenever an issue asks for an app icon, logo mark or brand icon.
---

# App icon craft (factory guide, 6 Dec 2026)

Written by the factory control session from Apple's Human Interface Guidelines, "App icons" (https://developer.apple.com/design/human-interface-guidelines/app-icons) and "Creating your app icon using Icon Composer" (https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer). Tom rejected icons drawn pixel by pixel with circles and lines: "the intent is good, the design is not". This is the bar.

## What makes an icon professional

1. **One idea, one focal point.** The icon is a symbol, not an illustration. A child should name it after one glance. Remove anything that does not serve the idea.
2. **Vector, drawn with intent.** Write SVG by hand with real `<path>` curves (cubic Béziers), not a pile of primitives. Construct shapes on a grid: consistent stroke weights, matched corner radii, curves that meet tangentially, optical (not mathematical) centring — round shapes slightly larger than square ones, visual centre a little above the geometric centre.
3. **Bold silhouette.** Thick, confident shapes; no hairlines; negative space used on purpose. It must read at 29 px and in one colour (the TintedDark render shows this).
4. **Restrained colour.** One background (flat or a gentle two-stop gradient) and one or two foreground colours. High contrast between symbol and background. No more than three hues.
5. **No text, no photos, no UI screenshots, no rounded corners in the art.** iOS masks the corners. Do not draw the squircle yourself.
6. **Leave room.** Keep the symbol inside the central ~80% of the 1024 canvas; nothing important near the edges.
7. **Layers, not effects.** Put background and foreground in separate layers of a `.icon` package (compose-app-icon). Do not paint shadows, blurs, glossy highlights or bevels into the art: Icon Composer adds Liquid Glass, lighting and depth. Fake 3D is what makes icons look amateur.
8. **Works in every appearance.** Check Default, Dark and TintedDark renders. In Dark, the background darkens and the symbol must still read; in Tinted, only the shape carries it.
9. **Original.** No resemblance to a known logo, mascot or character. Avoid colours that belong to famous apps (YouTube red, Spotify green, Netflix red, Facebook blue).

## Workflow in this factory

1. Read the brief in the issue. Pick 3–5 genuinely different metaphors (logo-designer, Phase 2), not variations of one.
2. For each, write `art/<name>-bg.svg` (1024×1024, full-bleed background only) and `art/<name>-fg.svg` (1024×1024, transparent, symbol only), using `viewBox="0 0 1024 1024"`, no width/height attributes, no external references.
3. Build `<name>.icon/` per compose-app-icon: `icon.json` with the background as the document `fill` (or a background layer) and the symbol as a layer with `glass: true` in one group; assets are the SVGs.
4. Render: `nf-mac icon <tree> <folder> <name>`. Open `-Default`, `-Dark`, `-TintedDark`, `-60` and `-29`. Judge against the list above. Iterate until it passes — expect several rounds per concept.
5. Present: the issue asks how. Usually Control uploads the PNGs to Linear for Tom.

## Self-review before you say it's done

- Squint at the 60 px render: is the idea instantly clear?
- Look at TintedDark: does the silhouette alone carry it?
- Would this look at home next to the icons of Apple's own apps? If it looks like clip art or a beginner's vector, simplify and refine the paths.
