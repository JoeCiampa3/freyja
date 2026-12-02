# Vendored JavaScript served by the app

Authored. Thread viewer brief 1, T1 (`docs/briefs/architecture/thread-viewer-brief1.md`, decision 6): the app adds no vendored script. It serves three existing ones from their one home each, at `/vendor/<file>`; there is no copy in this directory. `tests/test_ui_server.py` checks the hashes below against the files at their homes.

| File | Home | Package | Version | Licence | Licence text | sha256 of the file |
|---|---|---|---|---|---|---|
| `d3.min.js` | `tools/roadmap/viewer/` | d3 (`dist/d3.min.js`) | 7.9.0 | ISC | `tools/roadmap/viewer/d3.LICENSE.txt` | `f2094bbf6141b359722c4fe454eb6c4b0f0e42cc10cc7af921fc158fceb86539` |
| `marked.min.js` | `tools/roadmap/viewer/` | marked (`marked.min.js`) | 12.0.2 | MIT | `tools/roadmap/viewer/marked.LICENSE.txt` | `15fabce5b65898b32b03f5ed25e9f891a729ad4c0d6d877110a7744aa847a894` |
| `three.min.js` | `tools/landmark-picker/vendor/` | three (`build/three.min.js`) | r160 | MIT | `tools/landmark-picker/vendor/LICENSE-three` | `170c6789f43217c96b3170f4b42fafe135de7f7cd48497a4218f9757ee1d49fa` |

## Fonts

Thread viewer brief 1, Amendment 2 (T9b; Joe approved these two fonts by committing the amendment): Cormorant Garamond (500, 600 and 500 italic) and IBM Plex Mono (400), served from `fonts/` at `/static/fonts/<file>` and declared in `graph.css`. They are available app-wide; only the thread graph uses them until Joe asks for more. Each is the Latin subset Google Fonts serves (`fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=IBM+Plex+Mono`, fetched 2026-12-01); Cormorant Garamond's upright file is a variable font that covers both 500 and 600. The licence texts are the google/fonts repository's `ofl/cormorantgaramond/OFL.txt` and `ofl/ibmplexmono/OFL.txt`; the second had CRLF line endings, converted to LF here. `tests/test_ui_render.py` checks the hashes below.

| File | Family, style, weight | Version | Licence | Licence text | sha256 of the file |
|---|---|---|---|---|---|
| `fonts/cormorant-garamond-normal-latin.woff2` | Cormorant Garamond, normal, 500 to 600 | Google Fonts v21 | OFL 1.1 | `fonts/OFL-cormorant-garamond.txt` | `d80df8ff5aecd299a61549f9e29ab1ed0b9b05f4ea71d50fe978e07d5240b235` |
| `fonts/cormorant-garamond-italic-latin.woff2` | Cormorant Garamond, italic, 500 | Google Fonts v21 | OFL 1.1 | `fonts/OFL-cormorant-garamond.txt` | `4fb55a7a6d564d428061fe12c82c896264bcc8b7f0b52840bf88e0db5b91256f` |
| `fonts/ibm-plex-mono-400-latin.woff2` | IBM Plex Mono, normal, 400 | Google Fonts v23 | OFL 1.1 | `fonts/OFL-ibm-plex-mono.txt` | `7ced53420784c93cecccb7c27237594f0e41e5a7990581565f0aef8eda9e9d2f` |
| `fonts/OFL-cormorant-garamond.txt` | the licence | | | | `60700d351cac4650c51f3f9db318d2a420f8b45052dba2715eb5fec41f0f6956` |
| `fonts/OFL-ibm-plex-mono.txt` | the licence | | | | `37784b44044a4ffd9256702b7c0982c37e5c8887ba90c6dca0479aea93dc898d` |

## Upgrades

How each script was fetched and checked is recorded at its home (`tools/roadmap/viewer/VENDORED.md` for d3 and marked). three.js's version is the `REVISION` constant `"160"` near the head of the file. To upgrade one, replace it at its home and update the row here and there.

`marked` does not sanitise its output. The app renders Markdown only through `FreyjaLogic.renderMarkdown` (`static/logic.js`), whose renderer escapes raw HTML and reduces images to their alt text; the page's Content-Security-Policy (the roadmap server's) forbids inline scripts.
