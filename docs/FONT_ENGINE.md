# LNK Studio — PixelLab AI Generator Font Engine

**Target release:** 0.2.2  
**Status:** Catalog, recommendation, Fontsource metadata sync, Fontsource/Google Fonts TTF download, custom TTF/OTF import and downloaded-TTF resource embedding implemented. Generated projects with embedded fonts open and render correctly in PixelLab (checked with calibration sheets and measured PSD conversions); open/save/reopen persistence still requires a device test.

## 1. Goals

- Give the generator a curated starter library plus the searchable full Fontsource directory after synchronization.
- Recommend families by visual direction and text role.
- Track family metadata, variants, source and license state.
- Refresh provider metadata from Fontsource.
- Download compatible TTF files from Fontsource or the Google Fonts repository.
- Import user-supplied TTF/OTF files with explicit license declarations.
- Preserve native editable text in PLP projects.
- Never invent an undocumented PLP font property.

## 2. Architecture

```text
Design brief
    │
    ▼
Font Intelligence
    ├── style classifier / tags
    ├── role matcher (headline, title, body, caption)
    └── pairing policy (max 2–3 families)
    │
    ▼
Font Catalog API
    ├── curated seed catalog
    ├── full Fontsource directory synchronization
    └── LNK custom family records
    │
    ▼
Font Asset Manager
    ├── Fontsource API + jsDelivr TTF download
    ├── Google Fonts repository TTF download + license file
    ├── custom TTF/OTF import + SHA-256
    └── variant and local-availability tracking
    │
    ▼
PLP Compatibility Layer
    ├── validate intended family/weight/style
    ├── embed selected TTF as a PLP resource
    └── rendering verified in PixelLab; save/reopen persistence pending
    │
    ▼
PLP Writer → editable .plp
```

## 3. Source responsibilities

| Source | Responsibility | Current implementation |
|---|---|---|
| Google Fonts repository | TTF binary assets and each family's license file | `download_font` downloads a selected TTF variant and license text |
| Fontsource API/CDN | Family IDs, weights, styles, subsets, versions and published TTF variants | `sync_fontsource_catalog` merges the complete public font directory; `download_font(provider=fontsource)` fetches a selected TTF face |
| LNK custom library | User-provided proprietary or separately licensed typefaces | `import_custom_font` validates and stores TTF/OTF files locally |

Fontsource package IDs are only marked verified after a successful metadata sync. The first sync can add new Fontsource families beyond the curated seed. The package candidate alone is not proof that a package or variant exists. Fontsource can now supply TTF assets directly through its documented API/CDN. Google Fonts remains available as a second TTF source.

## 4. Catalog schema

Each family record contains:

- `id`, `family`, `category`, `tags`
- `providers`, `google_fonts_slug`
- `fontsource_package_candidate`, `fontsource_status`
- `license`, `license_status`
- `availability`, `variants`, `custom`
- after sync: `fontsource_id`, `fontsource_weights`, `fontsource_styles`, `fontsource_subsets`, `fontsource_type`, `fontsource_category`, `fontsource_variable`, `fontsource_version`, `fontsource_last_modified`

`catalog.seed.json` is the immutable starter seed, shipped inside the Python package (`src/psd2plp_mcp/data/`). `catalog.json` is created on first use and stores synchronized metadata and imported custom families. Do not overwrite `catalog.json` from the seed after user imports or provider syncs.

## 5. MCP tool contracts

| Tool | Purpose | Important inputs |
|---|---|---|
| `search_fonts` | Search family name, category and style tags | `query`, `category`, `limit`, `include_custom` |
| `recommend_fonts` | Rank font families for a design direction and text role | `style`, `usage`, `language`, `limit` |
| `get_font_details` | Read one family and its variants/provider/license state | `family_id` |
| `sync_fontsource_catalog` | Refresh Fontsource metadata | no required arguments |
| `download_font` | Download one TTF variant from Fontsource or Google Fonts | `family_id`, `weight`, `style`, `provider`, `subset` |
| `import_custom_font` | Import a custom TTF/OTF from `input/fonts/` | `filename`, `license_name`, optional family/designer/weight/style |
| `generate_plp` | Generate a PLP and embed the selected font faces (download or import them first) | per-text `font_family`, `font_weight`, `font_style` |

## 6. Storage layout

Paths below are relative to the data root: the repository checkout in development, `~/.psd2plp` for an installed package, or `PSD2PLP_HOME` when set. `PSD2PLP_OUTPUT_DIR` overrides only the output directory.

```text
data/fonts/
├── catalog.json                 # runtime mutable index (gitignored)
├── downloaded/<provider>/<font-id>/  # downloaded TTF files
├── downloaded/psd/<PostScriptName>.ttf  # fonts fetched for PSD conversion (scripts/fetch_psd_fonts.py)
└── custom/<family-slug>/              # imported TTF/OTF files

input/fonts/                     # import staging area (shared with MCP server)
output/<project>.plp
output/<project>.plp              # includes selected TTF resources when requested
```

## 7. Native PLP compatibility decision

The writer emits a `textTextFont.interval1.textsIntervalsFont` reference when a font resource (TTF or OTF) is supplied. The structure was compared with 17 native PixelLab projects: embedded fonts are real TrueType or OpenType/CFF (`OTTO`) files stored as `res/<id>` and referenced by the absolute path `/storage/emulated/0/pixelLab/presets/<project>/res/<id>`; fonts from PixelLab's own library are referenced by a relative path (`fonts/<folder>/<file>`) and are not embedded. A text can mix fonts through additional intervals (`interval2`, ...) that override `interval1` on a character range; the generator currently writes `interval1` only. Generated projects with embedded fonts render correctly when opened in PixelLab (measured with calibration sheets and PSD conversions); an open/save/reopen persistence test is still pending.

Therefore:

1. Keep the PLP text objects native and editable.
2. A downloaded or imported TTF/OTF is embedded in `res/` and referenced through the writer's `textTextFont.interval1.textsIntervalsFont` resource path.
3. This is the writer's current serialization contract, not yet proof of compatibility with every PixelLab version.
4. Compared with native PixelLab projects (done, see above).
5. Validate by opening, saving, closing and reopening the generated PLP in PixelLab on the target device.

A generated font resource renders correctly in the tested PixelLab version; this is not yet a guarantee for other versions or after a save/reopen cycle.

## 7.1 Text placement with the real font

Measured by exporting generated PLP files from PixelLab and comparing them with their sources (calibration sheets CALIB1 to CALIB6; text-only exports of PSDs, with horizontal texts within about 2 px).

- Baseline: `box_top + yMax x em`, where `yMax` is the font's global bounding box (table `head`). The ink therefore starts below `y`.
- Left margin: a fixed 5.7 units of the 708-unit reference space (8.7 px at 1080 px).
- Box width: PixelLab fits the box to the widest line; `textMaxWidth` only wraps and never widens it. `textAlignment` aligns lines relative to each other. A single line is centered or right-aligned by offsetting `x` with its measured ink width.
- `textAlignment` values: `17` and `49` center; `53` and `8388661` right; `8388659`, `51`, `8388657` and `8388658` left.
- Spacing: `textLetterSpacing` and `textLineSpacing` are integers (floats are ignored). One letter step is 0.0097 em (Photoshop tracking / 9.7). One line step is 1 unit of the reference space; the default pitch is the font's `hhea` ascent + descent + line gap.
- Rotation: the box pivots around its own center; its size is (widest advance + 2 margins) by ((`yMax` - `yMin`) x em + extra lines).
- Font files: PSD PostScript names (for example `PlusJakartaSans-Bold`) are resolved to local files in `pixelLab/fonts`, `pixelLab/fonts_old_backup`, `data/fonts/downloaded`, `data/fonts/custom` and the brand subset (override with `PSD2PLP_FONT_DIRS`). `scripts/psd_fonts.py` lists missing fonts; `scripts/fetch_psd_fonts.py` downloads them (static Google Fonts file, else an instance of the variable font made with `fonttools`).
- Known gap: Pillow measures widths without GPOS kerning, so the Python engine overestimates widths by 2 to 4 % (the browser's `measureText` is kerning-aware).

## 8. Security and licensing

- Custom imports accept only `.ttf` and `.otf` SFNT binaries; WOFF/WOFF2 and TTC are rejected.
- Font file size is limited to 32 MiB for imports.
- Google Fonts download is restricted to the official `raw.githubusercontent.com/google/fonts` repository and checks redirect host.
- Downloaded assets are limited to 16 MiB each.
- Custom filenames are restricted to a single file under `input/fonts/`; traversal and symlink escape are rejected.
- SHA-256 identifies duplicates and stored variants.
- Every custom import requires an explicit license declaration. The declaration is user-supplied and is not independently legally verified.
- Google Fonts license text is retained next to downloaded assets.

## 9. Verification

Automated tests currently cover:

- Fontsource TTF variant selection by weight, style and subset
- rejection of untrusted Fontsource CDN hosts
- safe repository-relative font resolution and path-traversal rejection
- embedding a supplied TTF into the PLP `res/` archive and writing the text font resource reference
- OTF embedding, and MCP `alignment`, spacing, `max_width`, `hidden` and `locked` fields reaching the PLP
- text placement with real font metrics (baseline, margin, anchoring, rotation pivot, tracking and leading units) and PSD font-name resolution

Still required:

- Live Fontsource API sync and TTF download in the deployed runtime
- Live Google Fonts TTF download in the deployed runtime
- PixelLab open/save/reopen test for generated PLP
- Android test for missing fonts and family fallback
- Kerning-aware text widths in the Python engine
- Mixed fonts, sizes and colors inside one text (only the first style run is placed with the real font)

## 10. Mobile/cloud deployment boundary

This package still uses a local Python MCP stdio process. Updating the plugin source does not make that process remotely reachable from ChatGPT Android. A later cloud release must host the same font/catalog/PLP services behind authenticated remote MCP endpoints and persistent object storage. Do not expose custom font uploads publicly or make private fonts world-readable by default.
