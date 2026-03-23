# Open Source Repo Polish Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Prepare this repository for public release by adding standard open-source metadata files, improving docs, and pushing the initial commit to the configured remote.

**Architecture:** Keep the existing Python package and crawler implementation intact, and focus on repository-facing files only: `LICENSE`, `.gitignore`, `README.md`, and project metadata in `pyproject.toml`. After polishing the repo, verify tests and commit the cleaned state to the existing GitHub remote.

**Tech Stack:** Git, Python, uv, Playwright, Markdown

**Feature Branch:** `main`

---

### Task 1: Review repository-facing files

**Files:**
- Modify: `README.md`
- Modify: `pyproject.toml`
- Create: `.gitignore`
- Create: `LICENSE`

**Step 1: Inspect current files**

Run: `ls -la && rg --files -g 'README.md' -g 'pyproject.toml' -g '.gitignore' -g 'LICENSE*'`
Expected: identify missing publishable metadata files

**Step 2: Confirm git remote**

Run: `git remote -v`
Expected: origin configured

### Task 2: Add standard open-source files

**Files:**
- Create: `.gitignore`
- Create: `LICENSE`

**Step 1: Write `.gitignore`**

Include Python caches, virtualenvs, Playwright session data, test caches, and generated output files.

**Step 2: Write `LICENSE`**

Use a permissive default license for public sharing.

### Task 3: Polish docs and metadata

**Files:**
- Modify: `README.md`
- Modify: `pyproject.toml`

**Step 1: Update project name and description**

Align repo-facing naming with `bilibili-video-desciption-crawler`.

**Step 2: Expand README**

Document features, setup, login flow, usage, output, and repo description.

### Task 4: Verify and publish

**Files:**
- No additional files

**Step 1: Run tests**

Run: `uv run --group dev pytest -q`
Expected: PASS

**Step 2: Review git status**

Run: `git status --short`
Expected: only intended files changed or added

**Step 3: Commit and push**

Run:

```bash
git add .
git commit -m "chore: prepare repository for open source release"
git push -u origin main
```

Expected: initial public-ready state pushed to the configured remote
