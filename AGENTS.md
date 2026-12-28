# fritillaria development rules

- Read `CONTRIBUTING.md` for project settings, version ownership and verification commands.
- Values of spreadsheets come from LibreOffice as they are shown, and layout from the file itself. Do not route spreadsheets through PDF.
- Hidden content stays out, and what is left out is announced in `Document.notices`. Test both whenever a reader changes.
- LibreOffice runs in a temporary profile with macros and link updates turned off. Keep it so.
- Do not state a measured result without its conditions. A figure measured on forms that a change was made with is not evidence for that change.
- Write public documentation in English. It must be sufficient without personal notes, private files or machine-specific paths.
- Use `mise run setup` after an intentional dependency change; use `mise run check` for validation. Checks must not resolve or update dependencies, and must not download models or datasets.
- Add behaviour-based regression tests for fixes and examine related input boundaries. Do not suppress checks globally to hide failures.
- Keep source-only edits, commit creation, history rewriting, push, tags and publication as distinct authorizations. Preserve other contributors' work.
- Report actual commands and results. CI configuration is not evidence that hosted CI ran, and a run with skipped tests is not evidence for what they cover.
