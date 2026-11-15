---
name: app-icon-design
description: "Use when designing, critiquing or exporting an app icon for iPhone, iPad, Mac, Apple Watch, Apple TV or Vision Pro, including Liquid Glass layers, Icon Composer files, dark, clear and tinted variants, alternate icons, or an icon that looks muddy, busy or off at small sizes. Based on Apple's Human Interface Guidelines for app icons."
---

# App icon design

The icon is the most-seen piece of your brand. It shows on the Home Screen, in Spotlight, notifications, Settings, share sheets and the App Store, often at tiny sizes and in appearances you didn't draw. Design for all of those, not for the 1024 px artboard.

Source: [Apple HIG, App icons](https://developer.apple.com/design/human-interface-guidelines/app-icons), [Creating your app icon using Icon Composer](https://developer.apple.com/documentation/xcode/creating-your-app-icon-using-icon-composer) and [Configuring your app icon](https://developer.apple.com/documentation/xcode/configuring-your-app-icon). Apple revises this page often (last change October 2026). If a rule here matters to a decision, check the live page.

## 1. Find the idea first

Before drawing, write one sentence: what single thing should someone think of when they see this icon? Then pick one object, symbol or mark that carries it.

- **One idea, few shapes.** Simple icons are recognised fastest. Fine detail turns to noise once the system adds its own highlights and shadows, and vanishes at small sizes.
- **Leave space.** The background can be a plain colour or gradient. You don't need to fill the canvas.
- **Filled, overlapping shapes** work well. Overlaps plus some transparency give depth for free.
- **Illustration, not photography.** Photos are full of detail that breaks at small sizes, in dark and tinted modes, and when split into layers. Draw a graphic version that keeps only what matters.
- **No screenshots or copied UI.** Don't put standard controls or a picture of your app's screen in the icon.
- **No Apple hardware.** Replicas of Apple products are not allowed.
- **Avoid hairlines and sharp points.** Very thin strokes and sharp corners lose crispness at small sizes. Use solid weights and soft corners.

### Text

Use text only when it is essential to the brand. Icon text can't be localised or read by VoiceOver, is usually too small, and the app name often sits right under the icon anyway.

- A single letter or monogram is fine if it helps recognition.
- Never add instructions ("Play", "Watch") or labels like "New" or "For visionOS".
- Convert any text to outlines before export, since SVG drops fonts.

## 2. Build it in layers

On iOS, iPadOS, macOS and watchOS the icon is a background plus one or more foreground layers. The system turns these into Liquid Glass: specular highlights, refraction, translucency and shadows that react to light and adapt by size and OS version. tvOS uses 2 to 5 layers for its parallax focus effect. visionOS uses a background plus 1 or 2 layers, rendered as a 3D object.

**Workflow (iOS, iPadOS, macOS, watchOS):**

1. Start from Apple's app icon production template (Apple Design Resources) so the grid, shape and canvas are current. Otherwise use a 1024 x 1024 px canvas (1088 x 1088 px for watchOS).
2. Draw in any vector tool. Put each colour or element you might want to tweak per appearance on its own layer, ordered back to front.
3. Name layers with numbers that increase from back to front (`1-base`, `2-mark`, `3-shine`). Icon Composer sorts alphabetically.
4. Strip anything Icon Composer should own: blurs, shadows, highlights, opacity, translucency, and the background fill or gradient.
5. Export each layer as SVG. Use PNG only for mesh gradients, raster art or SVG features Icon Composer can't read. Never export the canvas mask.
6. Open Icon Composer (Xcode > Open Developer Tool > Icon Composer). Drag the files in. Folders become groups.
7. Organise into **at most four groups**. Groups are the depth layers the system renders, back to front.
8. Set the background in Icon Composer (solid or gradient). Set fills, opacity and Liquid Glass per group.
9. Preview every platform and appearance (see section 4), then save as `AppIcon` and drag it into the Xcode project. The App Icon field in the target's General tab must match the filename.

**Layer rules:**

- **Hard edges on foreground shapes.** Feathered or soft edges fight the system's highlights and shadows.
- **Vary opacity** in foreground layers for depth. Import layers fully opaque and set transparency in Icon Composer, so you see how it interacts with the glass.
- **Background stands out but supports.** If it's a gradient, check it under the system lighting. If you import a background image, it must be full-bleed and opaque.
- **Vector over raster.** SVG or PDF stays sharp at every size. PNG (lossless) for anything raster.

### Liquid Glass settings in Icon Composer

| Setting | What it does |
|---|---|
| Mode: Individual | Effects apply to each layer in the group separately |
| Mode: Combined | Effects apply to the group as one object |
| Specular | Off, Automatic (default), Inside or Outside the artwork edge |
| Blur, Translucency, Shadow | Per-group material controls |
| Refraction | Layers pick up colour and shape from what's behind them |
| Effects toggle (layer) | Turns Liquid Glass off for one layer |

Older OS versions (before 27) show specular only for Inside or Outside, and ignore refraction. For releases that predate Liquid Glass, Xcode generates a flat icon from the Icon Composer file at build time. If you want your old icon to keep showing on old releases, stay on an asset catalog instead.

## 3. Shape, masking and size

You supply **square (or rectangular) unmasked layers**. The system applies the mask. Pre-rounded corners spoil the highlights and give jagged edges.

| Platform | Canvas | Final shape | Appearances |
|---|---|---|---|
| iOS, iPadOS, macOS | 1024 x 1024 px square | Rounded rectangle | Default, dark, clear light, clear dark, tinted light, tinted dark |
| tvOS | 800 x 480 px landscape | Rounded rectangle | None |
| visionOS | 1024 x 1024 px square | Circle | None |
| watchOS | 1088 x 1088 px square | Circle | None |

- **Keep the subject centred.** Corners and circular masks crop the edges. Be strictest for watchOS and visionOS. Use the template grids.
- The system scales down for Settings, notifications and the like. You normally supply one size.
- Colour spaces: sRGB, Gray Gamma 2.2, or Display P3 (P3 not on visionOS).

## 4. Appearances: default, dark, clear, tinted

On iOS, iPadOS and macOS people choose how their icons look. Anything you don't design, the system generates.

- **Same features in every variant.** Don't swap elements in and out. People should find your app instantly after switching modes.
- **Derive dark from light.** Keep the palette's spirit with complementary colours and avoid anything glaringly bright. Coloured backgrounds usually give the best contrast in dark mode.
- **Expect clear and tinted to be quieter still.** The test: is it still visible, legible and recognisable as a grey or tinted silhouette? If the idea depends on colour alone, it fails here.
- Preview in Icon Composer: pick platform on the left, appearance on the right. For clear and tinted choose Mono, then Options. Add your own wallpaper as a background to check transparency.
- If you use an asset catalog instead: tinted is a grayscale image, dark has a transparent background so the system backdrop shows through.

### Alternate icons

iOS, iPadOS, tvOS and compatible visionOS apps can let people pick an alternate icon in settings (for example a team crest in a sports app).

- Each one must clearly belong to your app. Never one that looks like a different app.
- On iOS and iPadOS every alternate needs its own dark, clear and tinted variants.
- Alternates go through App Review and follow the same design rules.
- List them in the Alternate App Icon Sets build setting and switch with `setAlternateIconName(_:completionHandler:)`.

## 5. Don't fake the effects

The system adds highlights, shadows between layers, bevels, blur and glow, and they move. Baked-in effects are static and clash with them. If you do add one on purpose, test it in Icon Composer, in a simulator via Device Hub and on a real device. Use groups to apply effects to several layers at once.

## 6. Platform notes

- **Consistent everywhere.** Use one design across all platforms you ship, so nobody mistakes it for several apps.
- **tvOS:** keep a safe zone. Focus scaling and parallax crop edges, foreground layers more than the background. Any text goes on the top layer. Build the image stack in the asset catalog (up to 5 layers, `.lsr` from Parallax Exporter).
- **visionOS:** don't draw holes or dents in the background layer. The system shadows make them pop out instead of recede. Up to 3 layers, `.xlsr` files.
- **watchOS:** no black background. Lighten it so the icon doesn't disappear into the black watch face.

## 7. Review checklist

Run through this before calling an icon done.

- [ ] One idea, describable in a sentence. Recognisable at 40 px with eyes half closed.
- [ ] No photo, screenshot, UI control, Apple hardware or non-essential text.
- [ ] No hairlines, sharp points or soft-edged foreground shapes.
- [ ] Square, unmasked layers. Subject centred within the template grid.
- [ ] No baked-in shadows, highlights, blur or glow (or each one tested deliberately).
- [ ] At most four groups. Vector where possible. Text outlined.
- [ ] Default, dark, clear light, clear dark, tinted light and tinted dark all previewed and still recognisable.
- [ ] Same core features in every variant and every platform.
- [ ] watchOS background isn't black. tvOS content is inside the safe zone.
- [ ] Every alternate icon has its own dark, clear and tinted versions.
- [ ] Checked on a real device on a busy wallpaper and a plain one.

For the shipping side (asset catalog, Info.plist and App Store checks before upload) use `apple-preflight`. For the wider brand feel use `premium-feel`.
