# eDocs: A Collection of Tech Guides and Notes

A personal collection of field guides and notes on self-hosting, homelab infrastructure, and local AI. Each guide is written in Markdown and rendered as a standalone HTML page; the rendered pages are published as a static site.

**Site:** https://eyalezer.github.io/eDocs/

---

## 🌐 The Published Site

-   **How publishing works:** GitHub Pages serves this repo's `main` branch as-is (`.nojekyll`, no build step, no runners). Publishing is pushing: `bash scripts/publish.sh` runs the guardrails and then pushes `main`; the site updates within a minute. There is no deploy branch and no build artifact — the repo *is* the site. Use `bash scripts/publish.sh --check` to run the guardrails without pushing.
-   **Naming:** every page directory contains an `index.html`, and that is its URL (`/`, `/guides/homelab/`, …). The Markdown source sits next to the page it renders (`guides/homelab/homelab.md` → `guides/homelab/index.html`). The root `index.html` is the hub. Note pages pair the same way but sit flat next to their md (`notes/gpu-tuning.md` → `notes/gpu-tuning.html`).
-   **Link form:** links point at explicit `index.html` files, not bare directories — `file://` browsing (opening the repo straight from disk) can't resolve directory links, and reading locally matters more than a clean address bar. Directory URLs still work on the live site if you type them (`/guides/homelab/`).
-   **Guardrail:** `scripts/check_site.py`, run by the publish script: internal links must resolve, nothing still links to the old `output.html` names, and every guide page keeps its Markdown source beside it. There is no CI workflow on purpose — the site publishes without runners, so the guardrails run at publish time instead.

---

## 📁 What's in the Repo

| Path | Status | Contents |
| --- | --- | --- |
| `index.html` | live | Site hub — links to every guide page |
| `guides/streaming/` | live | Sunshine & Moonlight local streaming (`streaming.md` + page) |
| `guides/ai/` | live | Local AI model hosting (`local-hosting.md` + page) |
| `guides/homelab/` | live | Self-hosting on a Raspberry Pi, the nerdnest stack (`homelab.md` + page) |
| `guides/setup/` | planned | Setup and installation tutorials — empty for now |
| `guides/tools/` | planned | Tool-specific usage guides — empty for now |
| `specs/` | planned | Detailed technical specifications — empty for now |
| `notes/` | reference | Field notes for the AI + gaming box: GPU power cap & undervolt (`gpu-tuning.*`), CPU & BIOS tuning (`cpu-tuning.*`) |
| `scripts/` | tooling | `check_site.py` (guardrails) and `publish.sh` (publish pipeline) |

---

## 📚 Key Documents

The Markdown sources, in case you prefer raw text to the rendered pages:

*   **[Sunshine & Moonlight Local Streaming Guide](guides/streaming/streaming.md)**
*   **[Local AI Model Hosting](guides/ai/local-hosting.md)**
*   **[Self-Hosting on a Raspberry Pi — The nerdnest Stack](guides/homelab/homelab.md)**

---

## ✍️ Adding a Guide

1.  Create `guides/<topic>/` and write `<topic>.md` there.
2.  Build the rendered page as `guides/<topic>/index.html` (one self-contained file: inline CSS/JS, no external dependencies beyond web fonts).
3.  Add a card to the root `index.html` hub and a line to the table above.
4.  Run `bash scripts/publish.sh` — it checks the site and pushes.