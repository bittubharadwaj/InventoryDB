# REPO_BLUEPRINT.md

**Purpose:** This is a standing instruction set for restructuring any data engineering, analytics, or AI/ML project folder into a clean, recruiter-ready public GitHub repo. It is written to be handed to a coding agent (Claude Code or similar) along with a path to a specific project. The agent should read Section 6 first to figure out which project type it's dealing with, then apply the relevant parts of Sections 1-5 and 7.

**How to use this with a coding agent:** Point the agent at a project folder and say something like: "Apply REPO_BLUEPRINT.md to this project." The agent should inventory what's already there, identify the project type using Section 6, propose (or make) the folder changes in Section 1, fill in the README using the Section 2 skeleton with real project details, add the missing supporting files from Section 3, apply the hygiene standards in Sections 4-5, and finish with the Section 7 checklist. If something is ambiguous (e.g., which license, whether to squash history), the agent should ask rather than guess.

---

## 1. Folder Structure

### Baseline structure (applies to almost every project)

```
project-name/
├── .github/
│   └── workflows/
│       └── ci.yml              # lint + test on push/PR
├── data/
│   ├── raw/                    # original, untouched data — gitignored
│   ├── interim/                # intermediate transforms — gitignored
│   ├── processed/              # final, model/analysis-ready data — gitignored
│   └── sample/                 # small, safe, committed sample so the repo is runnable
├── docs/                       # any extra docs beyond the README (design notes, diagrams)
├── notebooks/                  # exploration only — numbered, e.g. 1.0-jd-initial-eda.ipynb
├── src/
│   └── project_name/           # importable package — the real logic lives here, not in notebooks
│       ├── __init__.py
│       ├── config.py
│       ├── data.py
│       └── ...
├── tests/                      # mirrors src/ structure
├── .env.example                # documents required env vars, no real values
├── .gitignore
├── LICENSE
├── README.md
├── requirements.txt            # or pyproject.toml — see Section 3
└── Makefile                    # optional — convenience commands (make setup, make test, make run)
```

### Rules for `data/`
- **Never commit raw or large data.** `data/raw/`, `data/interim/`, and `data/processed/` are gitignored by default.
- Commit a small `data/sample/` (a few hundred rows or a truncated file) so a reviewer can run the project without hunting down a dataset.
- If the project genuinely needs to version larger files, use **Git LFS** for anything up to a few hundred MB, or **DVC / a download script** for anything bigger. Don't just commit a 2GB CSV.
- If data is sensitive (PII, proprietary, scraped under unclear terms), don't commit even a sample — describe the schema in the README instead and use synthetic/mocked sample data.

### Project-type additions (see Section 6 for the full decision table)
Add only what the project type actually needs — don't create empty placeholder folders.

- **Streaming / batch data pipeline (orchestration-heavy):** add `pipelines/` or `dags/`, `plugins/` (custom operators/hooks if using Airflow), `include/` (SQL files, external assets), and a `.airflowignore` if using Airflow so the scheduler doesn't try to parse test/config files as DAGs.
- **ML / AI application (RAG, agents, classic ML):** add `models/` (trained artifacts, or a `models/README.md` pointing to where they're hosted if too large to commit), `api/` or `services/` (the serving layer — FastAPI routes, RAG/agent logic), and `evals/` (evaluation harness and results).
- **Analytics / dashboard project:** if using dbt, follow dbt's own convention inside `models/`: `models/staging/` (source-conformed, one model per source table, prefixed `stg_`), `models/intermediate/` (business logic, prefixed `int_`), `models/marts/` (final business-conformed tables, prefixed `fct_`/`dim_`), plus `macros/`, `seeds/`, `snapshots/` at the project root. If it's a BI/dashboard project instead, add `dashboards/` for exported dashboard definitions or screenshots.
- **Research project:** add `paper/` (writeup, LaTeX/Markdown source), `experiments/` (one folder per experiment run, with config + results), `references/` (citations, background reading), and `reports/figures/` (generated plots).

### Config files at the root
Keep root-level config minimal and standard: `pyproject.toml` (or `setup.cfg`) for package metadata and tool config (ruff, pytest, mypy), `dbt_project.yml` if it's a dbt project, `docker-compose.yml`/`Dockerfile` if the project is containerized, `Makefile` for convenience commands. Don't scatter config across a dozen custom files — consolidate into `pyproject.toml` wherever the tool supports it.

---

## 2. README Template

Fill in every `<!-- -->` comment with real content, then delete the comment. A hiring manager should be able to understand what this project does and why it's impressive within about 60 seconds of landing on this page — lead with the one-liner, the diagram, and the results; save deep detail for later sections.

```markdown
# Project Name

<!-- One sentence. What does it DO, not what it IS.
     Bad: "A data engineering project using Azure and PySpark."
     Good: "Ingests 40M+ streaming events/day and serves them to a RAG assistant with sub-3% hallucination rate." -->

<!-- BADGES — only include ones that are actually true and actually wired up.
     Don't add a "build passing" badge if there's no CI. Don't add a license badge
     if there's no LICENSE file. A wrong badge is worse than no badge. -->
![Build Status](https://img.shields.io/github/actions/workflow/status/<username>/<repo>/ci.yml?branch=main)
![Python](https://img.shields.io/badge/python-3.11-blue)
![License](https://img.shields.io/github/license/<username>/<repo>)

<!-- Optional: a screenshot, GIF, or the architecture diagram (see below) right here,
     above the fold. Visuals do more work than paragraphs at this stage. -->

## Problem / Motivation

<!-- 2-4 sentences. What real-world problem does this mirror? Why did you build it?
     Tie it to something a hiring manager recognizes — e.g. "Startups running
     support-ticket triage manually lose hours a day; this automates first-pass
     classification and routing." Avoid "I built this to learn X" as the primary
     framing — that's true but not what a reviewer is scanning for. -->

## Architecture

<!-- Use a Mermaid diagram — GitHub renders Mermaid natively in README.md, no image
     export needed. Replace this example with your actual data/system flow. -->

```mermaid
flowchart LR
    A[Source: e.g. Event Hub] --> B[Ingestion: e.g. ADF/Databricks]
    B --> C[Storage: e.g. Delta Lake]
    C --> D[Transform / Quality Checks]
    D --> E[Serving Layer: e.g. RAG API]
    E --> F[Consumer: e.g. Dashboard / App]
```

## Tech Stack

<!-- Table format scans faster than a paragraph of tool names. -->

| Layer            | Tools / Technologies              |
|-------------------|-----------------------------------|
| Ingestion          | <!-- e.g. Azure Event Hubs, ADF --> |
| Processing         | <!-- e.g. PySpark, Databricks --> |
| Storage            | <!-- e.g. Delta Lake, ADLS Gen2 --> |
| Serving / API      | <!-- e.g. FastAPI, LangChain --> |
| Orchestration      | <!-- e.g. Airflow, Fabric pipelines --> |
| Testing / CI       | <!-- e.g. pytest, GitHub Actions --> |
| Deployment         | <!-- e.g. Docker, Kubernetes --> |

## Setup and Run

<!-- Assume the reader has zero context and hasn't talked to you. Every command
     should be copy-pasteable and actually work on a clean clone. -->

```bash
# 1. Clone
git clone https://github.com/<username>/<repo>.git
cd <repo>

# 2. Set up environment
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# fill in .env with your own values — see .env.example for what's required

# 4. Run
python -m src.project_name.main
# or: make run
```

<!-- If there's a live demo, link it prominently here too:
     **Live demo:** https://your-deployed-app.example.com -->

## Results / Impact

<!-- Use REAL numbers. If you don't have a before/after, don't invent one — describe
     what the system does quantitatively instead (throughput, latency, accuracy,
     precision/recall, cost per call). Vague claims like "significantly improved
     performance" read as filler and undermine credibility more than omitting the
     section would. -->

- <!-- e.g. Processes ~40M events/day with a p95 ingestion latency of 2.1s -->
- <!-- e.g. Cut hallucination rate from 11% to 3.2% (measured via Ragas eval harness) -->
- <!-- e.g. Reduced downstream data-quality incidents from ~3/week to near zero -->

## Key Challenges and What I Learned

<!-- 2-4 bullets. Be specific about a real technical decision or trade-off, not
     generic ("I learned a lot about Python"). This is often what a technical
     interviewer asks about first, so it should be true and defensible. -->

-
-

## Future Improvements

<!-- Shows you can scope beyond "done." Keep it short and concrete. -->

- [ ]
- [ ]

## About Me

<!-- Name, one-line role/focus, and 2-3 links (LinkedIn, portfolio, email). Keep it short —
     this is a footer, not a bio. -->

Built by [Your Name](https://linkedin.com/in/yourprofile) — Data/AI Engineer, MS CS.
[Portfolio](https://yoursite.example.com) · [LinkedIn](#) · [Email](mailto:you@example.com)
```

---

## 3. Supporting Files Checklist

Every repo needs, at minimum:

- **`.gitignore`** — start from GitHub's official Python template and layer on data-science additions: `__pycache__/`, `*.py[cod]`, `.venv/`/`venv/`, `.ipynb_checkpoints/`, `.env`, plus data/model globs (`data/raw/`, `data/interim/`, `data/processed/`, `*.csv`, `*.parquet`, `*.pkl`, `*.pt`, `*.pth`, `*.safetensors`). Commit the `.gitignore` file itself, and add it **before** the first commit of real content — not after something sensitive is already tracked.
- **`LICENSE`** — default to **MIT** unless told otherwise. It's short, permissive, and the standard choice for personal portfolio repos. Only deviate (e.g. Apache-2.0) if there's a specific reason (patent concerns, a stated preference).
- **`requirements.txt`** (or `pyproject.toml` + lockfile for a more modern setup) — the priority is that a reviewer can `pip install -r requirements.txt` and have it just work. If using Poetry or `uv`, still export a `requirements.txt` alongside for maximum accessibility. Use `environment.yml` instead/additionally only if the project has real conda dependencies (e.g. GPU/CUDA stacks).
- **`.env.example`** — list every environment variable the project needs, with placeholder values, e.g.:
  ```
  AZURE_STORAGE_CONNECTION_STRING=your-connection-string-here
  OPENAI_API_KEY=your-api-key-here
  DATABASE_URL=postgresql://user:password@localhost:5432/dbname
  ```
  Never put a real secret in this file. `.env` (the real one) stays gitignored always.
- **`CONTRIBUTING.md`** — only add this if the project is genuinely positioned as open to outside contributions (e.g. it's a tool others might use/extend). For a solo portfolio project, skip it — an empty or boilerplate CONTRIBUTING.md adds noise without signal.

---

## 4. Documentation and Code Hygiene Standards

### Docstrings
- Default to **Google-style docstrings** for application/pipeline code — compact and readable:
  ```python
  def load_events(source: str, batch_size: int = 1000) -> pd.DataFrame:
      """Load events from the given source in batches.

      Args:
          source: Path or connection string to the event source.
          batch_size: Number of records to fetch per batch.

      Returns:
          DataFrame of loaded events, one row per event.
      """
  ```
- Use **NumPy-style** instead if the project is scientific-computing/stats-heavy (long parameter lists, lots of array shapes) — pick one style per repo and stay consistent throughout.
- Every public function/class gets a docstring. Private helpers (`_helper_name`) can skip it if the function is short and self-evident.

### Comments
- Comment the **why**, not the **what** — the code should already say what it does. A comment earns its place when it explains a non-obvious trade-off, a workaround, or a business rule that isn't visible from the code itself.
- Prefer type hints over comments for documenting types (`def process(df: pd.DataFrame) -> dict[str, float]:` beats a comment saying "df is a dataframe").

### Notebooks
Recruiters and technical reviewers sometimes open `.ipynb` files directly, so:
- **Clear all outputs before committing.** Set up `nbstripout` (or `nb-clean`) as a pre-commit hook so this happens automatically rather than relying on remembering to do it manually.
- **Restart and run top-to-bottom** before committing, so the notebook actually executes in order — a notebook with out-of-sequence execution counts signals sloppy exploratory work.
- **Use markdown cells to narrate** — a notebook that's just code cells with no explanation reads as a scratchpad, not a deliverable.
- **Follow a naming convention:** `<number>-<initials>-<short-description>.ipynb`, e.g. `1.0-jd-initial-eda.ipynb`, `2.0-jd-feature-engineering.ipynb`.
- **Move reusable logic out of the notebook and into `src/`.** Notebooks are for exploration and presentation; production logic (data loading, transforms, model code) belongs in importable modules that the notebook then calls.

---

## 5. Git Hygiene

### Commit message convention
Use **Conventional Commits**: `<type>(<optional scope>): <description>`

Common types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`.

Examples:
```
feat(ingestion): add Event Hub streaming source
fix(pipeline): handle null values in schema-drift check
docs(readme): add architecture diagram and results section
test(transform): add unit tests for dedup logic
```

Avoid non-descriptive messages like `fix`, `update`, `wip`, `asdf` — these are one of the first things a technical reviewer notices when they click into commit history, and they signal the opposite of the care you want the repo to convey.

### Cleaning up messy history before going public
- If the existing history is mostly noisy WIP commits (`wip`, `fix typo`, `still broken`, `asdf`), **squash it into a small number of logical, well-described commits** before making the repo public or listing it on a resume. A reasonable target sequence: scaffolding → data ingestion → transformation/business logic → tests → CI → docs.
- Use interactive rebase (`git rebase -i <base-commit>`) or start a fresh `main` branch and re-commit the final state in clean, logical chunks if the history is beyond easy salvage.
- **Do not rewrite history that others have already pulled from a shared branch.** For a personal project that hasn't been shared/forked by anyone else, cleaning history before first public release is fine and recommended.
- If the existing history already tells a reasonably coherent build story (even if imperfect), it's fine to leave it — a messy-but-real history is better than history that's fake-tidy. The goal is removing genuine noise, not manufacturing a fictional linear narrative.

---

## 6. Adaptation Guide

Use this table to decide what applies before touching Sections 1-5. Most of this candidate's projects will likely fall into the **hybrid** row — a data pipeline feeding an AI/ML layer — since that's the strongest positioning for a combined Data/AI Engineer profile.

| Project Type | Add These Folders | Skip These | README Emphasis |
|---|---|---|---|
| **Streaming / batch data pipeline** (Data Engineer) | `pipelines/` or `dags/`, `plugins/`, `include/`, `.airflowignore` if Airflow | `models/` (ML sense), `paper/`, `evals/` | Architecture diagram showing source → transform → sink; throughput, latency, and SLA numbers in Results |
| **ML / AI application** (AI Engineer — RAG, agents, classic ML) | `notebooks/` (exploration only), `api/` or `services/`, `models/` (if fine-tuned or if pointing to hosted weights), `evals/` | `dags/`, `paper/` (unless research-heavy) | Eval harness metrics (precision/recall, hallucination rate, latency), live demo link, architecture diagram of ingestion → embedding/inference → serving |
| **Analytics / dashboard project** (Analytics Engineer) | dbt: `models/staging/`, `models/intermediate/`, `models/marts/`, `macros/`, `seeds/`, `snapshots/`, `dbt_project.yml`. Non-dbt: `dashboards/` | `pipelines/`, `models/` (ML sense) | Tech stack table (warehouse + BI tool), before/after query performance or a business metric the dashboard influenced |
| **Research project** | `paper/`, `experiments/`, `references/`, `reports/figures/` | `pipelines/`, `api/` | Problem statement/motivation, methodology, reproducibility instructions (exact steps to reproduce results) |
| **Hybrid Data/AI project** (data pipeline feeding an AI system — often the strongest option) | Combine the pipeline folders from row 1 with the serving/evals folders from row 2 | `paper/` (unless there's a genuine research component) | One end-to-end diagram spanning ingestion through AI serving; both data-quality metrics AND model/eval metrics in Results |

When in doubt about which row a project fits, default to whichever row matches where most of the code complexity actually lives — a project that's 80% pipeline and 20% "then it calls an LLM" is still row 1 with a note in the architecture diagram, not row 5.

---

## 7. Final Polish Checklist

Run through this immediately before making a repo public or listing it on a resume:

- [ ] Repo **description** (the "About" field on GitHub, not the README) is filled in with one clear sentence
- [ ] **5-8 topics/tags** added (language, framework, domain, project type — e.g. `python`, `pyspark`, `azure`, `data-engineering`, `streaming`)
- [ ] README renders correctly on GitHub — check that the Mermaid diagram actually renders, tables display properly, and all links work
- [ ] **No secrets committed** — check current files AND git history (a secret committed once and later removed is still in history; if this happens, scrub it with `git filter-repo` or BFG, or start a clean history)
- [ ] `.gitignore` is in place and actually excludes `data/raw/`, `data/interim/`, `data/processed/`, and `.env`
- [ ] `LICENSE` file present
- [ ] Live demo link works, if applicable (this is one of the highest-value signals in the whole repo — test it right before publishing, not a week before)
- [ ] Commit history is clean and messages are meaningful (Section 5)
- [ ] Notebooks have cleared outputs and run top-to-bottom without errors
- [ ] CI badge is green, if CI is configured (don't add a CI badge for a workflow that isn't actually passing)
- [ ] If this is a flagship project, it's **pinned** on the profile — cap pinned repos at 2-4 total; unpin anything weaker when a stronger project replaces it
- [ ] Every claim in the README (numbers, features, "deployed," "production") is true and something you could defend if asked about it live