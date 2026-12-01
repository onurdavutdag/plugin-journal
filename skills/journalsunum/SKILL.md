---
name: journalsunum
description: >-
  Bu skill, AKADEMİK bir sunum hazırlamak için kullanılır: kongre sözlü bildirisi, kongre
  posteri, tez savunması, seminer / olgu sunumu / journal club ve bunlar için kısa video /
  animasyonlu şekil. Kullanıcının kendi
  manuscript'inden (journalwriter çıktısı ya da input/ klasöründeki tez, docx, sonuç
  tabloları) ya da verilen bir makaleden anlatıyı kurar, slayt bütçesini süreye göre
  belirler, atıf dizelerini journal-s-zotero'dan alır, taslağı kullanıcıya onaylatır ve
  render işini alt-ajanlarına devreder (deste → journalsunum-s-pptx, poster →
  journalsunum-s-poster). Tetikleyiciler: "kongre sunumu hazırla", "bildiri sunumu",
  "poster hazırla", "70×100 poster", "tez savunması sunumu", "seminer slaytları", "journal
  club sunumu", "olgu sunumu", "makaleden sunum çıkar", "bu desteyi eleştir", "savunma videosu hazırla", "animasyonlu şekil". Genel .pptx mekaniği (açmak, okumak,
  birleştirmek) bu skill'in değil global `pptx` skill'inin işidir; docx atıf/kaynakça
  journal-s-zotero'nundur.
---

# Sunum — academic presentation from manuscript to deck or poster

Build a congress talk, a poster, a thesis defence or a seminar deck from the user's own
material, in the user's language, and hand rendering to the sub-agents. This skill
decides *what* goes on the slides and gets it approved; it never draws a slide itself.

## Boundaries (read first)

- **Academic presentation work is this skill's.** Generic `.pptx` mechanics — open, read,
  merge, split a deck someone sends — belong to the global `pptx` skill, which triggers on
  its own. When a request is only "read this deck" or "merge these two files", say so in
  one line and let that skill take it.
- **Citations on slides:** the strings come from `journal-s-zotero` (agent, `Task`), printed
  as text by the render agents. The docx citation/bibliography authority
  (`commands/journal.md` §4, `CLAUDE.md` §9) is unchanged; nothing here runs
  `zotero_docxatifbas.py`, which is python-docx and cannot target a `.pptx`.
- **NotebookLM's own slide/infographic artefacts** are not this skill's output path; they
  are source material at most.
- **Nothing is fabricated:** no claim without a source in the material, no citation from
  memory, no figure redrawn from memory, no poster text the author did not approve.
- **The source manuscript is not this skill's to edit (#1038).** A correction found while
  checking a slide (a date, a "first described" claim) goes into the deck only. The thesis or
  submitted paper changes only when the user names that file; offer it as its own yes/no,
  never bundled with the deck change (a bundled offer + "işle" edited a final thesis that was
  then reverted, 2026-12-01).

## Flow

### 1. Clarify the job — no defaults

Get from the user (take what the conversation already holds; do not re-ask):

- **Type:** congress oral · poster · thesis defence · seminar / case / journal club.
- **Duration** (talks) or **organiser + printer rules** (poster: maximum size, orientation,
  delivery format, bleed/margins, colour mode — with where each rule came from).
- **Audience** and whether **Q&A is inside the slot**.
- **Language** of the slides (TR / EN) — asked, never assumed from the material.
- **Source material.** Run
  `PYTHONIOENCODING=utf-8 python "${CLAUDE_PLUGIN_ROOT:-$(pwd)}/scripts/hammadde_oku.py" --list`
  and offer the checkout's `input/` inventory (docx · pdf · pptx · xlsx/csv · md/txt — a
  `.pptx` in the job's folder `input/<stamp> <job>/` (formerly `input/pptx/`) is the user's own draft or template → "Draft-deck mode"); a
  `no_input_root` JSON (exit 2) means `JOURNAL_PLUGIN_HOME` must point at the checkout root
  — say so, then ask for a path. For a journal club, the source is the paper (PDF) and the
  user's notes.
- **Citation style** for slide references: the journal profile's `citation_style` if a
  manuscript with a profile exists, otherwise ask (Vancouver is the usual congress default).

Ask with one `AskUserQuestion` per missing group, not one per field.

### 2. Resolve the workspace

`PYTHONIOENCODING=utf-8 python "${CLAUDE_PLUGIN_ROOT:-$(pwd)}/skills/journalstyle/scripts/journalstyle_calismaklasoru.py" "<source file>" --no-scaffold`
— `--no-scaffold` because a presentation job needs no journal-profile folders: without it the
script creates empty `yayinstili/` and `authorguidelines/` beside the user's own files (#816,
2026-11-03); the output folders are created by the first `cikti_yolcoz.py` write. Use the returned `mode`, `sources_dir`, `outputs_dir` and **`stamp`** (`YYYYMMDD HHMM`, this
job's start); never a literal `output/` or `ciktilar/`. A source under `input/<job>/` returns
`mode: "plugin-home-job"`, `output_layout: "flat"`: then `outputs_dir` is `output/<job>/`, every
`cikti_yolcoz.py` call adds `--duz` (no `pptx/`, `js/`, `png/` level — everything side by side) and
`office_kopru.py` gets `--out-dir "<outputs_dir>"` instead of `--outputs-root`. Otherwise outputs follow the 1.22.0 layout —
one extension subfolder each, the stamp at the end of the name, every path resolved by the
plugin-root `scripts/cikti_yolcoz.py` and never composed by hand: `<outputs_dir>/pptx/<stem>_sunum
<stamp>.pptx` (deck) with its generator in `js/` and the previews in `png/` + `jpg/`; for a
poster the package folder `pptx/<stem>_poster <stamp>/` (manifest, assets, audits — kept whole
because the asset check refuses paths outside the manifest's folder) and the copied deliverables
`pptx/<stem>_poster <stamp>.pptx` + `pdf/<stem>_poster <stamp>.pdf`. Pass `outputs_dir` and the
same `stamp` to every sub-agent of the job. `input/` is never written. Each new file pushes the
earlier versions of the same document into `<ext>/yedekler/` (1.23.0; per document since 1.24.0 —
another deck in the folder is never moved) — a previous deck is found there, not overwritten.
**Exception — a deck the user is co-editing (#992, 2026-11-25):** once the user has opened and
saved a delivered deck in PowerPoint, a small change (text, one slide's format, removing an
element) is written into that same file in place, with no new stamp: check that it is not locked,
copy it to scratch, edit and verify the copy, re-hash the original to confirm the user did not
save in the meantime, then overwrite it. A rebuild or a new deck still gets a new stamped file.
Why: three stamped versions in one hour forked the user's own edits, a backup move failed on the
open file, and the user said "yeni dosya oluşturma mevcut dosyayı güncelle".

### 3. Read the material

`hammadde_oku.py "<file>"` (`--outline`, `--heading`, `--sheet`, `--pages` to narrow);
`skills/journalstyle/scripts/journalstyle_docxyapicikar.py` for a manuscript's structure.
Note the 1–3 core messages, the figures and tables that carry them, and every claim that
will need a reference on a slide. A manuscript or thesis figure that will be reused on a slide or
in a video gets journalpeerreview's **figure content pass** first (Stage 5): open the image, check its
burned-in labels against the text's abbreviations and its printed or drawn measurements against
Results. A mismatch goes back to the author before the figure goes on a slide, because on screen it
reaches the jury (#414, 2026-10-04). A number printed inside such a figure is the **example case's**
value unless its caption says otherwise: when its labels are re-typed on a slide, a results or
conclusion slide carries the thesis mean ± SD read from the text and a method slide carries the name
only — a slide never shows two values for one variable (#1020, 2026-11-29: "E-MLA: 7,3°" stood beside
"Salınım 16,6 ± 11,9°"). A font size the user states in feedback on one slide is the deck-wide floor:
update the brief's constants and re-scan every slide before the next edit (#1018).

**The user's own clinical photos (any mode, not only Draft-deck)** go through a photo-set pass
before the outline (#817, 2026-11-03):
1. Convert phone HEIC with `ffmpeg -i x.HEIC -frames:v 1 x.jpg` into the scratchpad. The source folder
   is never written. Drop MD5-identical duplicates.
2. Review the set on contact sheets and sort each photo by operative step.
3. De-identify the copies:
   - Crop faces, including staff in the background.
   - Photos of a fluoroscopy monitor carry patient number, hospital, operator and time in the corners.
     Mask everything outside an inscribed circle over the image disc. Rectangle masks miss text and
     leave notched corners.
   - Check tray and label photos too: sterilisation cards carry lot/expiry dates and handwriting.
4. Show the doubtful items to the user before any of them is used.
5. Read each de-identified copy back.
6. Hand the render agent only those copies. Copy them next to the outputs (`<outputs_dir>/jpg/`), because
   the generator re-reads them on every rebuild.

### 4. Structure — call the advisor automatically

**Before drafting any slide, call `journalsunum-s-danisman` with the `Task` tool** (do not
wait for approval), passing: type · duration · audience · Q&A placement · language · the
material's outline and the candidate messages · an existing deck's text dump if the job is
a critique. What comes back is defined in the agent's **"Output Format"**: budget, skeleton,
citation slots, reminders, practice minimum (+ critique). Do not restate the contract here.

### 5. Sources for the slides

- **Citation slots** from the skeleton → one `journal-s-zotero` call (`Task`) with the list
  of sources (DOI/PMID/title) and the style; it returns formatted strings (and adds missing
  items to the library only with the user's approval, as its own contract says). Keep the
  map; send only deltas on later passes. A `zotero_closed` return with the write already
  approved is this skill's step: check for a `zotero.sqlite-journal` lock, start Zotero, wait for
  the connector ping (127.0.0.1:23119) and re-invoke; ask the user only when that fails (2026-09-24).
- **Unsourced claim** that must appear on a slide → `journalresearch` (skill) first, then
  the zotero call. Never type a reference from memory.
- **Seminar / journal club / literature deck** → `journal-s-notebooklm` (`Task`) following
  **"Call procedure"** in `${CLAUDE_PLUGIN_ROOT:-$(pwd)}/references/notebooklm-r-rehber.md`;
  what it returns is content to verify, never a citation.

### 6. Draft and approve the outline

Write the outline in the user's language and voice: for every slide — number · title · the
one message · body text (≤ 4 bullets, ≤ 8 words each) · the visual (which figure/table,
simplified how) · speaker note (the sentence the slide exists to say + the transition, written
as bare `• ` bullets — one sentence per line, never a paragraph; the source of each sentence is
listed beside it in the OUTLINE only, never written into the deck's notes; layout in
`journalsunum-r-yapi.md` §7) ·
citation strings to print. Backup slides after the last slide, each with the question it
answers. Apply the user's global number/percentage/p-value format (TR comma and `%`
before, EN period and `%` after).

Show it and **get explicit approval** (`AskUserQuestion`: approve / change / add / remove).
Nothing is rendered before that yes.

**Poster:** instead of an outline, assemble the **evidence packet**
(`journalsunum-r-poster.md` §4): exact title/authors/affiliations/contact, the approved
section texts, figures as local PNG/JPEG with captions, reference strings, organiser and
printer rules with sources, QR target. Get the user's approval of every text verbatim —
the poster agent renders exact text and will refuse anything unapproved.

### 7. Render — hand to the sub-agent

- **Deck:** `journalsunum-s-pptx` (`Task`) with the approved outline, the design choices
  (palette for the topic, fonts, 16:9 or the user's template), the citation strings,
  `outputs_dir`, the `stamp`, the stem and **`designer: yes | no`** — `yes` by default for a congress or
  seminar deck, `no` when the user supplied their own template (PowerPoint Designer
  rewrites layouts) or asked for none. It returns the JSON block in its "Output Format":
  file path, validation, `office` (PowerPoint found or not), visual-check result, remaining
  issues, `designer_handoff`. If it returns `blocked: pptx skill not installed`, relay the
  fix line to the user verbatim — the skill is a machine-level dependency (README →
  Requirements).
  The brief states the user's font floors as numbers (titles and body, read from their standing
  rule, else `journalsunum-r-tasarim.md` §2), and says that **panel labels, arrow legends and
  on-image captions are body text** under that floor; only a source ("Kaynak:") line, the
  references slide and the slide-number chip may be smaller (#991, 2026-11-25: labels briefed at
  18 pt to match older decks against a 24 pt rule; the user caught it).
  - **`designer_handoff: opened`** → PowerPoint is on the user's screen with the Designer
    ("Tasarımcı") pane open on the finished deck. Tell them so, in one line: pick a design per
    slide, **save**, come back. Ask (`AskUserQuestion`: *bitti / vazgeç / şimdi değil*).
    On *bitti*, re-invoke `journalsunum-s-pptx` with `mode: reaudit` and the same path; its
    report (`generator_stale: true`) replaces the first one. On *vazgeç* the first report
    stands and the deck as generated is the deliverable.
  - `opened_no_pane` → the deck is open; the user reaches Designer from the Design tab.
- **Poster:** `journalsunum-s-poster` (`Task`) with the packet, `outputs_dir` and the `stamp`. First
  pass returns `needs_approval` with the manifest path and the content hash — show both to
  the user, get approval, then re-invoke with the approval fields; it then runs the full
  pipeline and returns status, output path, `pdf` (exported through PowerPoint when it is
  installed and the export plan has no blocker, else `manual`) and the checklist state.
  Items it marks `manual` (PowerPoint Accessibility Checker, printer proof, author sign-off)
  are handed to the user as their steps, never claimed. Designer is never offered for a poster.

### 8. Report

One block: what was produced (path), slide/backup count or poster geometry, what was
verified (package validate · **text budget** — how many slides were over the §2 ceiling and
what was fixed · visual pass — through PowerPoint, through LibreOffice, or skipped and
why · package/layout audits · PDF export), the Designer hand-off state, what remains manual,
and the practice minimum from the advisor. Offer the next step in the same line: a critique
pass on the rendered deck, the poster's PDF / print proof, or a lightning version.

Before a deck the user has saved in PowerPoint is reported as delivered, strip
`ppt/changesInfos/*` (with its relationship and `[Content_Types].xml` override) and blank
`dc:creator` / `cp:lastModifiedBy`: PowerPoint re-adds the editor's name and account id there on
every save, and the privacy scan does not list them (#994, 2026-11-25).

## Critique mode

"Bu desteyi eleştir" / "yayına hazır mı bu sunum": read the deck through
`journalsunum-s-pptx` (text dump + grid), pass both to `journalsunum-s-danisman`, return
its critique and the pitfall findings; edit only if the user asks, through the render
agent's edit path.

## Draft-deck mode — the user's own deck in its job folder

"Taslağımı iş klasörüne koydum, gerisini hallet" / "bu desteyi bitir / toparla /
kongreye hazırla". The user's draft (`.pptx`, or a `.potx` template) sits in its job folder
`input/<stamp> <job>/` (1.30.0; a legacy `input/pptx/` still works); `hammadde_oku.py --list` shows it under `by_type.pptx`. It is **source
material, never an output**: nothing under `input/` is written.

1. Step 1 as usual — type · duration · audience · Q&A · language are still asked; the draft
   answers none of them. **Ask duration and Q&A placement first**, measure the draft (step 2),
   and set its slide count against the `journalsunum-r-konusma.md` §1 budget *before* any
   structure question is offered — an answer like "keep the structure", given before the budget
   is known, has to be re-litigated the moment the gap appears. State the gap inside the
   question: "draft 9 slides, budget ~4-5: merge / keep and report / cut".
   Ask one more thing here, **before** step 3's path choice: **does the look stay as in the
   draft, or change** (background, palette, the layout of a slide type)? A look change that
   touches every slide rules out the edit path — it is a rebuild, and the cheapest rebuild is
   the draft's own generator when one exists: check `<outputs_dir>/js/<stem> <stamp>.js` and
   whether its media are byte-identical (md5) to the draft's `ppt/media/` parts; if both hold,
   say so — regenerating from that generator reproduces the draft exactly and costs less than
   XML editing. Asking this after the path is chosen costs a full plan cycle (observed
   2026-09-13: a polish plan was approved, then "make the background light" arrived and the
   whole deck was regenerated).
2. **Read the draft** through `journalsunum-s-pptx` (`markitdown` text dump + a grid — through
   real PowerPoint when installed) **and measure it**:
   `python -B "${CLAUDE_PLUGIN_ROOT:-$(pwd)}/skills/journalsunum/scripts/journalsunum_destedogrula.py" "<draft>.pptx" --duration <minutes> --privacy --json`.
   **`--privacy` is not optional for a clinical draft.** A rendered slide hides what the file
   still carries: overlay text burned into 16-bit/TIFF fluoroscopy images (PowerPoint draws
   them clipped), a patient's name left in a video's shape name or alt text, initials or an ID
   number in body text or notes. Read `privacy.findings` before any media or text is reused:
   show the user each item (code · slide · value), ask whether it identifies a patient, and
   put only de-identified copies into the render brief (mask image overlays on the extracted
   pixels, rename shapes, drop initials). The findings are review items, not a verdict — a
   clean scan is not proof — and they never change the exit code. The scan reads only the formats
   it can open, so what it does not list is **not thereby clean**: burned-in identifiers are
   checked on the rendered PNGs of every imaging slide, not only on the files the scan names,
   and an embedded video is either inspected beyond its poster frame or reported as not inspected.
   Extract `ppt/media/` and view every image at full size, because a rendered slide shows what
   PowerPoint draws, not what the file carries.
   Pass the dump, the grid and the measured findings to `journalsunum-s-danisman` as an
   existing deck: it returns the critique and a skeleton **fitted to this draft** (which
   slides stay, merge, split, go to backup; where the budget is exceeded). The measurement
   is evidence for the critique, never a licence to edit — the draft is read-only, and the
   user's approved change list is the only thing that changes anything. Report an over-budget
   slide by its number and what the number is; let the user decide.
3. **Ask which of two paths** (`AskUserQuestion`): **(a) polish** — keep the draft's slides and
   look, apply the advisor's structural fixes through the render agent's **edit path** into
   `<outputs_dir>/pptx/<stem> <stamp>.pptx` (a stamp, not `_v2`; the draft is the template: `validate.py --original`,
   `designer: no` by default because Designer would re-lay out the user's own design — offer
   it explicitly); **(b) rebuild** — the draft's text and figures become material for steps
   4–7 and a new `pptx/<stem>_sunum <stamp>.pptx` is generated, `designer: yes` as for any new deck.
4. Show the fitted skeleton / change list and get approval (step 6); render (step 7); the
   Designer hand-off and the *bitti / vazgeç* re-audit apply exactly as in step 7.
5. Report (step 8) with one extra line: which draft slides were kept, changed, dropped.

A draft that is open in the user's PowerPoint at the time is read from disk as saved; say so
and ask them to save first if the file is newer in the app than on disk.

## Video / animated-figure mode (1.31.0)

"Savunma için video hazırla", "vida açılarını gösteren animasyon", "bu şekli hareketli yap". A short
video for a defence or talk is built here; no sub-agent renders it. The steps below replace steps 4–7.
Why: the C2 defence video (2026-10-04) was improvised end to end, and its traps came up one by one
(observation #419).

1. **Ask first, all in one `AskUserQuestion`:** aspect ratio (16:9 slide vs 2:3 / 9:16 portrait),
   duration, sound (none / music / narration), and where it will be played (embedded in a slide, or full
   screen). Language as in step 1. There are no defaults.
2. **Media sources:** pick one or more, and name each in the outline:
   - **Thesis/manuscript figures.** Run the figure content pass first (step 3). Remove burned-in
     annotations by inpainting, then redraw the geometry from traced points, never by eye.
   - **The user's screen recordings.** Trim the first and last frames: a recording often starts and
     ends on a lock screen or a notification showing personal data. A third-party app's recording
     carries a licence question: record it in the report and ask the user to name the app.
   - **A parametric scene.** Use a 3-D model the thesis already has (for example a Slicer mesh). Keep a
     **golden check**: one known value is recomputed from the scene and must match the thesis before any
     frame is exported.
3. **Geometry rule.** Draw an angle or a length only on the plane it was measured in. On a perspective
   3-D view a drawn ray misleads: a 47° ray appeared to pass through the canal. Switch to the orthographic
   view of that plane for the measurement shot. Every drawn value is compared with the printed one.
4. **Outline approval** as in step 6: shot list, duration of each shot, on-screen text, source of each
   number.
5. **Render:** frames → `ffmpeg -c:v libx264 -pix_fmt yuv420p -movflags +faststart -map_metadata -1`.
   Verify with `ffprobe` (duration, size, codec) and a contact sheet of every N-th frame, and read the
   contact sheet before reporting. The file comes from `cikti_yolcoz.py --uzanti mp4`; with a job folder
   it lands flat in `output/<stamp> <job>/`.
6. **Embedding in a deck** is a hand-off to `journalsunum-s-pptx` (edit path), with the video file and the
   slide it replaces.
7. **Report:** sources, the golden-check value, the open licence/privacy items, the output path.

The deck rules on AI-looking visuals still hold for slides. A video is made from the user's own figures,
recordings or model, never from generated imagery.

## Sub-agent routing table

| Job | Agent | Called |
|---|---|---|
| structure, budget, skeleton, critique | `journalsunum-s-danisman` | automatically, before any slide |
| deck render / edit / read | `journalsunum-s-pptx` | after outline approval |
| poster manifest, generation, audits | `journalsunum-s-poster` | after packet approval; twice (hash → approval → generate) |
| citation strings for slides | `journal-s-zotero` | when the skeleton names citation slots |
| literature for seminar / journal club | `journal-s-notebooklm` | per `notebooklm-r-rehber.md` |
| unsourced claim | `journalresearch` (skill) | before the zotero call |

**Delegation rule (critical):** every path in a brief is absolute —
`${CLAUDE_PLUGIN_ROOT:-$(pwd)}/skills/journalsunum/...` — because the sub-agent's working
directory is the user's workspace. Approval gates live here, not in the agents: a question
an agent returns is asked by this skill and the agent is re-invoked.

## Files

- `references/journalsunum-r-yapi.md` — narrative arc, manuscript → slide mapping, skeletons.
- `references/journalsunum-r-konusma.md` — the four oral types as parameter sets; timing,
  Q&A, backup, practice.
- `references/journalsunum-r-tasarim.md` — slide design invariants, typography, colour,
  layout, figures, pitfall checklist.
- `references/journalsunum-r-poster.md` — poster requirements, geometry, content rules,
  accessibility, release checklist.
- `references/journalsunum-r-postermanifest.md` + `journalsunum-poster-manifest-ornek.json`
  — the poster manifest schema and its deliberately invalid template.
- `scripts/journalsunum_*.py` — the poster pipeline (validate · inventory · palette · export
  plan · generate · inspect · layout), run by the poster agent; plus
  `journalsunum_destedogrula.py` (slide count vs duration **and the §2 text budget**, run by
  the deck agent and by draft-deck mode) over the `journalsunum_metinolcer.py` library.
- `${CLAUDE_PLUGIN_ROOT:-$(pwd)}/scripts/office_kopru.py` (plugin root, owned by no skill) —
  the Microsoft Office bridge the two render agents call: slide PNG + grid through real
  PowerPoint, PDF export, font-substitution check, the visible Designer hand-off. Optional:
  exit 2 `no_office` selects the LibreOffice / manual path.

Adapted from `k-dense-ai/scientific-agent-skills` (MIT) — provenance headers in each file,
licence in the root `THIRD_PARTY_NOTICES.md`.
