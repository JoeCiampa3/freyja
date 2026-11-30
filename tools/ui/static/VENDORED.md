# Vendored JavaScript served by the app

Authored. Thread viewer brief 1, T1 (`docs/briefs/architecture/thread-viewer-brief1.md`, decision 6): the app adds no vendored file. It serves three existing ones from their one home each, at `/vendor/<file>`; there is no copy in this directory. `tests/test_ui_server.py` checks the hashes below against the files at their homes.

| File | Home | Package | Version | Licence | Licence text | sha256 of the file |
|---|---|---|---|---|---|---|
| `d3.min.js` | `tools/roadmap/viewer/` | d3 (`dist/d3.min.js`) | 7.9.0 | ISC | `tools/roadmap/viewer/d3.LICENSE.txt` | `f2094bbf6141b359722c4fe454eb6c4b0f0e42cc10cc7af921fc158fceb86539` |
| `marked.min.js` | `tools/roadmap/viewer/` | marked (`marked.min.js`) | 12.0.2 | MIT | `tools/roadmap/viewer/marked.LICENSE.txt` | `15fabce5b65898b32b03f5ed25e9f891a729ad4c0d6d877110a7744aa847a894` |
| `three.min.js` | `tools/landmark-picker/vendor/` | three (`build/three.min.js`) | r160 | MIT | `tools/landmark-picker/vendor/LICENSE-three` | `170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa` |

How each was fetched and checked is recorded at its home (`tools/roadmap/viewer/VENDORED.md` for d3 and marked). three.js's version is the `REVISION` constant `"160"` near the head of the file. To upgrade one, replace it at its home and update the row here and there.

`marked` does not sanitise its output. The app renders Markdown only through `FreyjaLogic.renderMarkdown` (`static/logic.js`), whose renderer escapes raw HTML and reduces images to their alt text; the page's Content-Security-Policy (the roadmap server's) forbids inline scripts.
