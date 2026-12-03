# Review AI: web app (MVP)

A local Streamlit app for working through the findings of a `<stem>.review.json` report (schema 0.3) produced by
the `workpaper-quality` skill. You upload the reviewed workbook and the report, review one finding at a time,
apply safe Quick Fixes to a copy of the workbook, record decisions for Follow-ups, and download the modified
workbook and a review log.

The app does not run the review skill, does not re-evaluate rules, never resolves a Follow-up automatically, never
changes the uploaded file and makes no network calls. It consumes the `review.json` contract in
[`shared/`](../../shared/README.md).

Design: [docs/design-history/specs/2026-11-15-review-web-app-design.md](../../docs/design-history/specs/2026-11-15-review-web-app-design.md).

## Run

Requires [uv](https://docs.astral.sh/uv/). From this folder:

```bash
uv sync --frozen
uv run --frozen streamlit run app.py
```

Open http://localhost:8501. The server listens on `localhost` only, and usage statistics are off (`.streamlit/config.toml`).

To run it on a server instead, use the `Dockerfile` in this folder; requirements and settings for the platform team:
[docs/deployment.md](../../docs/deployment.md).

## Workflow

1. **Upload and validate.** Upload the workbook (`.xlsx` or `.xlsm`) and the report (`.json`). The report must have a
   supported `schema_version` (0.3); `skill_version` is shown but never decides compatibility. If the report names a
   different workbook, you must confirm before the review starts.
2. **Review.** The page has two parts, like the prototype `workpaper-review-V6_2`:
   - **Workbook (left):** the sheet as Excel shows it: fonts, colours (theme colours included), borders, alignment,
     column widths, row heights and merged cells, with sheet tabs at the bottom (hidden sheets greyed, with the
     number of open findings per sheet). Cells show their saved results with common number formats; *Show formulas*
     shows the formulas instead. Cells with findings carry a marker (■ Quick fix, ◆ Follow-up, faded once
     reviewed); the current finding is shaded, outlined and scrolled into view. Clicking a marked cell opens its
     finding; clicking any cell shows its address and formula in the formula bar.
   - **Decision panel (right):** Quick fixes / Follow-up switch, progress, *Filter* (status, rule, worksheet,
     theme), the finding list, *Finish review*, and the finding card: message, location chip, possible duplicates
     and other findings at the same cell, the proposed change, the decision controls, the comment, hidden-content
     choices, *Cell details* (value, formula, formatting and visibility as text), and Back / Next / Next open.
     Each list follows workbook tab, row and column order; findings at the same position retain report order.
3. **Decide.**
   - Quick Fix: *Apply fix* (only when the change is deterministic), *Reject*, *Mark as manually resolved*, *Keep open*,
     and *Undo* after applying. If the workbook no longer matches the report you see "The workbook has changed since
     this report was created." with *Cancel*, *Apply anyway*, *Mark as manually resolved* and *Keep open*.
   - Follow-up: *Resolved*, *Not applicable* or *Keep open*. Resolved and Not applicable need an explanation of at
     least 10 characters; placeholders such as TBD, TODO or N/A are refused.
4. **Finish.** *Generate outputs* rebuilds the workbook from the original plus your applied changes, runs the
   integrity checks and offers the downloads:
   `<stem>_reviewed.xlsx|.xlsm`, `<stem>_review_log.json` and `<stem>_review_package.zip`.

## Validate the skill

In the sidebar navigation, open *Validate the skill* instead of *Review the workpaper*. The
validator measures the skill against the workpaper; it never changes the workbook. Four steps, shown as
*1 Label → 2 Missed → 3 Check → 4 Results*:

1. **Label:** mark each finding *Real problem*, *False alarm* or *Duplicate*, with an optional comment. Findings follow
   workbook tab, row and column order, retaining report order at the same position. A finding with multiple locations
   appears once at its earliest position; ranges use their top-left cell. Findings without a cell position come after
   located findings on that tab, and findings without a matching sheet appear last.
2. **Missed:** select a cell or range in the workbook (click, shift+click or drag), pick the rule (or *Other*) and add
   a note. These are problems the skill did not report.
3. **Check:** all labels and misses on one page, with warnings for unlabelled findings and open suggestions.
4. **Results:** F2, recall and precision, the outcome counts, a per-rule table and the report download.

Every step ends with **◀ Back** (to the previous step; step 1 has none, so you never land on the upload page by
accident) and **Next ▶**. The step names at the top also jump straight to a step. Moving between steps keeps all the
work: labels, comments, misses and a half-filled *add a missed problem* form.

What is counted: **TP** = real problems labelled *Real problem*; **FP** = *False alarm*; **FN** = accepted misses.
Duplicate and unlabelled findings are not counted. Recall = TP ÷ (TP + FN), precision = TP ÷ (TP + FP),
F2 = 5PR ÷ (4P + R). A ratio that cannot be computed (zero denominator) shows "n/a"; F2 and F1 are 0 when recall
and precision are both 0.

On a trigger workpaper, rule tags in column A form an answer key. Tags with no matching finding appear as suggested
misses; confirm or dismiss each one. Nothing counts until it is confirmed. On a real workpaper there is no answer key,
so recall is measured against the problems the validator found.

*Download report* saves `<stem>_skill_validation.md`: run details, the score, the outcome and per-rule tables, the
labelled findings, the misses and notes. Nothing is written to the workbook.

**Save progress and continue later.** The validation lives only in the browser tab. To stop and continue later, click
*Save progress (.json)* at the bottom of any step (also in the *⋯* menu). It downloads
`<stem>_validation_session.json`: the labels, comments, missed problems, answer-key decisions, the current step and
the SHA-256 of the workbook and the report. It holds no workbook content. To continue, choose *Validate the skill*,
upload the **same** workbook and report plus the saved session in *Saved validation session*, and click
*Resume validation*: the app opens the step where you stopped. A session saved for a different workbook or report is
refused. Method: [docs/reference/validation-methodology.md](../../docs/reference/validation-methodology.md);
design: [docs/design-history/specs/2026-11-17-validator-mode-design.md](../../docs/design-history/specs/2026-11-17-validator-mode-design.md).

## Analyse validations

For developers and the rulebook owner. In the sidebar navigation, open *Analyse validations* and load the
`<stem>_skill_validation.md` reports written by *Validate the skill* (any number, any versions). Nothing is stored: load the
files again next time. Reports of the same Run ID are kept once; each run gets a label taken from its file name
(`…_skill_validation-Qwen-omp.md` becomes *Qwen-omp*), which you can edit or untick in the table.

- **Overview:** one row per run (skill version, F2, recall, precision, TP / FP / FN, answer key) and a chart of the chosen score
  by skill version. Filter by workbook and skill version above the tabs.
- **Totals:** TP / FP / FN and recall, precision, F2 over all selected reports, for all rules together and for each rule
  (counts summed, then scored), with a CSV download.
- **Rule:** pick a rule to see TP / FP / FN, recall and precision in each run, oldest version first; below, the rules with the most
  false alarms and the most missed problems over all selected runs.
- **Compare:** run A against run B by rule and location: appeared, disappeared, label changed, same, with both comments.
- **Comments:** every validator comment, filtered by rule, label, run or text.
- *Show rules under their current ID* counts rules renamed or merged on 25 Nov (for example `QLT-CMP-03` is now `WRK-PRC-02`)
  under the new ID. Every table has a CSV download; text that a spreadsheet would run as a formula gets a leading apostrophe.

A file that is not a validation report is refused with a message; a missing section, an unknown label or counts that disagree
with the findings are shown as notes and the rest of the file is still used. The reports hold the workbook name, locations and
comments: keep them in the team's own storage, not in Git. Format: [docs/reference/validation-report-format.md](../../docs/reference/validation-report-format.md).

## What is applied automatically

| Change in the report | Example | Applied |
|---|---|---|
| Text or number in one cell | `The invoices was checked.` → `…were checked.` | yes, if the cell still holds the 'before' value |
| Formula in one cell | `=SUM(B67:B68)` → `=SUM(B67:B69)`; typed `120` → `=A75*B75` (case `typed_value_replacing_formula`) | yes; Excel recalculates on open |
| Font name, size, bold, wrap | `font Carlito 11` → `font Arial 10`, `Calibri 16 bold` → `Arial 11 bold`, `…, no wrap` → `…, wrap text enabled` | yes, per cell, only the named properties |
| Column width | `column H width 2.0` → `column H width 15.375` | yes, if the column has its own width setting |
| Anything else | alternatives ("… or …"), ranges for values, narrower targets than reported, merged-cell interiors, protected sheets, sheet renames | no: *Mark as manually resolved* after changing it in Excel |

## How the workbook is written

The workbook is **never re-saved through openpyxl**, which would drop parts it does not know (sensitivity-label
metadata, threaded comments, slicers, custom XML, …). `review_app/core/package_patch.py` copies every package part byte
for byte and replaces only the exact XML element text of the changed cells or columns; fonts and cell formats are
appended to `styles.xml`. After cell edits `calcChain.xml` is removed and `fullCalcOnLoad` is set, so Excel recalculates
on open. openpyxl is used only to read.

Before a modified workbook can be downloaded these checks must pass: the output reopens; sheet names, order and
visibility are unchanged (except reveals you asked for); every formula and value outside the approved targets is
unchanged; the targets hold the approved change; merged ranges and defined names are unchanged; every other package
part is byte-identical; the VBA project of an `.xlsm` is unchanged; the extension is kept; the uploaded bytes are
unchanged. If any check fails, only the review log can be downloaded.

## Formats and limits

| | |
|---|---|
| `.xlsx`, `.xlsm` | review and write |
| digitally signed workbooks | review only (log export) |
| `.xls`, `.xlsb`, password-protected files | refused: save as `.xlsx` / `.xlsm` first |
| Workbook / report size | 25 MB / 5 MB |
| Findings per report | 5,000 |
| Workbook view | whole sheet up to 20,000 cells; larger sheets show 200 rows around the current finding |

Not shown in the workbook view: conditional formatting, data-validation arrows, comments and notes (a reported
comment location is still marked), images, charts, text boxes, freeze panes, outline groups and zoom. Uncommon number
formats show the raw value. Nothing is recalculated: a formula edited by a fix shows its formula until Excel opens the
file.

## Data handling

Everything stays in memory in this process: nothing is written to disk and nothing is sent anywhere. Logging records
metadata only (counts, ids), never cell values or comments. **The review is lost when the browser tab is closed or
refreshed**: download the review log before you leave.

## Development

The code is split into modes (`review_app/review/`, `review_app/validate/`) on top of shared code (`review_app/core/`); a mode can be
added or removed on its own. Map and rules: [docs/reference/web-app-modules.md](../../docs/reference/web-app-modules.md).

```bash
uv run --frozen pytest -q          # unit, workbook, module-boundary and Streamlit AppTest tests (tests/core, review, validate)
uv run --frozen ruff check .
uv lock --check
```

Tests use synthetic workbooks only. To also run them on a real report and workbook (never commit those files):

```bash
REVIEWAI_EXAMPLE_JSON=/path/to/WP.review.json REVIEWAI_EXAMPLE_XLSX=/path/to/WP.xlsx uv run --frozen pytest -q
```

`review_app/core/schema/review-report.schema.json` is a copy of `shared/review-report.schema.json`; a test fails if they
differ. When the skill schema changes: skill schema → `shared/` → this copy.

## Manual acceptance (in Excel)

For the Trigger example and two Cash `.xlsm` dummies, apply a value, a formula, a font and a column-width fix, generate
the outputs and open the reviewed workbook in Excel Desktop:

- [ ] no repair prompt;
- [ ] edited formulas show results after opening (for example `Lead!B70` = 600);
- [ ] fonts and column widths changed only where approved;
- [ ] sensitivity label and macros (for `.xlsm`) are still present;
- [ ] the uploaded workbook is unchanged.

## Manual acceptance (browser)

Not yet run (the automated tests cannot drive a browser; the workbook component was checked in a simulated DOM).
With the Trigger pair and one Cash `.xlsm` dummy:

- [ ] the current finding's sheet is shown, its cell outlined and scrolled into view;
- [ ] markers are visible; clicking a marked cell opens its finding; clicking another cell updates the formula bar;
- [ ] *Show formulas* switches the cells and stays on when moving to another finding;
- [ ] sheet tabs switch sheets; hidden sheets appear greyed with "(hidden)";
- [ ] *Apply fix* shows the new value or format in the grid at once; *Undo* restores it;
- [ ] the largest Cash sheet (about 4,500 cells) appears within about two seconds;
- [ ] the page fits a laptop screen without scrolling the whole page.
