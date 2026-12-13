# eDocs: A Collection of Tech Guides and Notes

Welcome to eDocs! This repository is a personal collection of public documentation, guides, and notes on various tech topics.

The goal is to share knowledge and provide useful, up-to-date information.

---

## 🚀 Getting Started

All documentation is written in Markdown (`.md`). You can browse the repository directly to find the document you need.

If you are looking for a specific guide, please check the list of key documents below or use the search functionality provided by the repository host.

### Directory Structure

-   `/guides/ai`: AI-related guides (local model hosting, etc.)
-   `/guides/homelab`: Home-lab and self-hosting guides
-   `/guides/setup`: Step-by-step setup and installation tutorials
-   `/guides/tools`: Tool-specific documentation and usage guides
-   `/guides/streaming`: Streaming-related guides and tutorials
-   `/specs`: Detailed technical specifications for projects
-   `/notes`: Quick notes and reference material
-   `/scripts`: site guardrails and the publish script

---

## 🌐 The Published Site

This repo is also a static site: **https://eyalezer.github.io/eDocs/**

-   **How publishing works:** GitHub Pages serves this repo's `main` branch as-is (`.nojekyll`, no build step, no runners). Publishing is pushing: `bash scripts/publish.sh` runs the guardrails and then pushes `main`; the site updates within a minute. There is no deploy branch and no build artifact — the repo *is* the site. Use `bash scripts/publish.sh --check` to run the guardrails without pushing.
-   **Naming:** every page directory contains an `index.html`, and that is its URL (`/`, `/guides/homelab/`, …). The Markdown source sits next to the page it renders (`guides/homelab/homelab.md` → `guides/homelab/index.html`). The root `index.html` is the hub.
-   **Guardrail:** `scripts/check_site.py`, run by the publish script: internal links must resolve, nothing still links to the old `output.html` names, and every guide page keeps its Markdown source beside it. There is no CI workflow on purpose — the site publishes without runners, so the guardrails run at publish time instead.

---

## 📚 Key Documents

Here are some of the most frequently accessed documents. Add new important guides to this list as they are created.

*   **[Guide: Sunshine & Moonlight Local Streaming Guide](guides/streaming/streaming.md)**
*   **[Guide: Local AI Model Hosting](guides/ai/local-hosting.md)**
*   **[Guide: Self-Hosting on a Raspberry Pi — The nerdnest Stack](guides/homelab/homelab.md)**
*   *(More documents will be linked here)*

---

## ✍️ How to Contribute

Contributions are welcome! If you find something that is out of date, unclear, or missing, please feel free to open an issue or submit a pull request.

1.  **Clone the repository** to your local machine.
2.  **Create or edit** the relevant Markdown (`.md`) file in the appropriate folder.
3.  **Commit your changes** with a clear and descriptive message.
4.  **Push your changes** and open a pull request for review.

If you are unsure where to add new documentation, please mention it in an issue.