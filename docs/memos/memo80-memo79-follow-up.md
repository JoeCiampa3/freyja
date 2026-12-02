STATE: base 9f823babce11 | brief architecture sha256:cbb8d3e98538, ariadne sha256:4513767c67df | snapshot sha256:492fe816e6d8 | tests 3063/3067 | dirty no

(`fy state` ran on the committed tree at 9f823ba, clean, and reported the full suite run just before it on the same tree key: 3038 passed, 0 failed, 29 skipped, 25 of them `inputs` tests not run again, 910.3 s. This memo's final text and `docs/STATE.md` are committed together after it.)

# Memo 80: memo 79's follow-up: citable clauses in adr-0007 and adr-0042, and record ids open the record page

Brief: none; the prompt's two changes, on your approval of memo 79's findings 1 and 9. No new gates. Nothing is stamped or signed off.

Commits:
- fdd9dc5: the clause labels of adr-0007 and adr-0042.
- 8dc9ffc: record ids open the record page.
- Then this memo, and after `fy state` its final text with `docs/STATE.md`.

## Decision summary

- **What this means for Freyja.** A load case can now cite any numbered clause of adr-0007 (D1 to D11) or adr-0042 (D1 to D6); `adr-0042 D1`, the arm joint-centre rule, resolves. Clicking a record's id anywhere in the app opens its record page, which carries the dossier, the authored record and what its kind adds.
- **Numbers:** 17 labels made bold, and no other line of either record changed apart from one dated Amendments entry each. The thread's 74 generated files are unchanged. `fy test --quick` passed at both commits: 1426 and 1427 passed, 1 skipped. The full suite before this memo's commit: 3038 passed, 0 failed, 29 skipped, 910 s.
- **Decisions for you:** none. The other five records without labels (adr-0001, 0002, 0004, 0036, 0038) are untouched, as you asked.
- **What would change this:** a clause of either record that `evidence.has_clause` does not resolve (the new test checks every one), or a record id that opens anything but `#/thread/<id>` (the peek, search and `--open` tests check it).

## 1. adr-0007 and adr-0042: clause labels as bold runs (fdd9dc5)

- Each clause line opened with plain text, "D1. **Authority.** …", and the resolver accepts only a bold run (`**D1` then a space, a full stop or a parenthesis) or a heading. Each label is now `**D1.**`, so the line reads "**D1.** **Authority.** …". The 11 lines of adr-0007 and 6 of adr-0042 changed in that one respect; nothing else in either record changed.
- Each record's `## Amendments` section gains one dated entry (2026-12-02), stating it as a factual correction with no decision change and naming memo 79 finding 1 as its cause (CONVENTIONS section 8).
- Test: `tests/test_thread_evidence.py::test_the_numbered_clauses_of_adr_0007_and_adr_0042_resolve`. Every label from D1 to the last resolves through `evidence.has_clause`, the label after the last does not, and `adr-0042 D1` and `adr-0007 D1` are asserted by name. It failed before the edit: none of adr-0007's eleven resolved.
- The decisions page now shows 11 and 6 anchors on these records, and their amendment counts are 6 and 4.
- The same commit carries `roadmap/STATUS.md` and `roadmap/state.json`, regenerated after your sign-off commit 03662ad (frontier 29 to 27). They are not part of the task, and the commit message names them.

## 2. Record ids open the record page (8dc9ffc)

- `tools/ui/peek.record_href(id)` gives `#/thread/<id>`. The peek uses it, so `fy ui --open <record id>` follows it too, and search's catalog uses it. Before, all three opened `#/files/thread/dossiers/<id>.md`.
- Tests that pinned the dossier route, and why they changed:
  - `tests/test_ui_address.py::test_a_peek_for_every_kind`, the `seg.upper_arm` row: the peek's href is the record page.
  - `tests/test_ui_address.py::test_the_open_flag_resolves_through_the_peek`: `--open seg.upper_arm` opens the record page.
  - `tests/test_ui_graph.py`, the "Enter opens the record" and "double-click opens the record" checks: since T10 they accepted either the record page or the dossier route. They now accept only the record page. They did not fail before the change, because the graph already opened the record page; they are narrowed so the old route cannot come back.
- Added: `tests/test_ui_search.py::test_a_record_id_finds_its_record_page`. For three record ids, the first search result is the record page.
- Before the change, three tests failed: the two in `test_ui_address.py` and the new search test. The commit message says "the three changed and the new test failed before the change", which reads as four; three is right.
- `tests/test_ui_record.py` still counts the record page's links into dossiers (`dossierLinks`). That counts links inside the page, not a route, so it is unchanged.

## My mistakes

- **I appended the new evidence test with a shell heredoc,** against rule 1, minutes after memo 79 listed the same mistake. It applied intact; I checked the text and that the test failed for the right reason. Every other edit here used the editor, apart from the bolding itself, a single-line `sed` substitution restricted to lines beginning `D<n>. `. Its diff is exactly the 17 label lines.
- **The commit message of 8dc9ffc overstates the failing tests by one,** as above.

## Timings

| Run | Result |
|---|---|
| `fy test --quick`, fdd9dc5 | 1426 passed, 1 skipped, 226.03 s |
| `fy test --quick`, 8dc9ffc | 1427 passed, 1 skipped, 232.16 s |
| `fy test`, before this memo's commit | 3038 passed, 29 skipped, 910.28 s |
