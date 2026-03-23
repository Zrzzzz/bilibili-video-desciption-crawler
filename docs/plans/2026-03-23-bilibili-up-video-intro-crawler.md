# Bilibili UP Video Intro Crawler Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use executing-plans to implement this plan task-by-task.

**Goal:** Build a uv-managed Python CLI that uses Playwright to let the user scan a QR code for Bilibili login and then export all videos and descriptions for a target UP account.

**Architecture:** Use a persistent Playwright Chromium context so login state can be reused across runs. Resolve the target UP mid from a URL or numeric uid, fetch signed Bilibili video-list API pages with cookies from the Playwright context, normalize the response into a simple `VideoRecord` model, and export the result to JSON and/or CSV.

**Tech Stack:** Python 3.11+, uv, Playwright, pytest

**Feature Branch:** `n/a-no-git-repo` ← **CRITICAL: Include this. Subagents need it.**

---

### Task 1: Create project skeleton

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `src/bili_crawl/__init__.py`
- Create: `src/bili_crawl/__main__.py`
- Create: `src/bili_crawl/cli.py`
- Create: `src/bili_crawl/crawler.py`
- Create: `tests/test_cli_helpers.py`

**Step 1: Write the failing test**

```python
from bili_crawl.cli import resolve_mid


def test_resolve_mid_accepts_numeric_id():
    assert resolve_mid("123456") == "123456"
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_helpers.py::test_resolve_mid_accepts_numeric_id -v`
Expected: FAIL with `ModuleNotFoundError` or `ImportError`

**Step 3: Write minimal implementation**

```python
def resolve_mid(raw_target: str) -> str:
    return raw_target
```

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_helpers.py::test_resolve_mid_accepts_numeric_id -v`
Expected: PASS

**Step 5: Verify branch and commit**

```bash
git branch --show-current  # Expected to fail in this workspace because there is no git repo
```

### Task 2: Add failing tests for helper behavior

**Files:**
- Modify: `tests/test_cli_helpers.py`
- Modify: `src/bili_crawl/cli.py`
- Modify: `src/bili_crawl/crawler.py`

**Step 1: Write the failing test**

```python
def test_resolve_mid_extracts_space_url_mid():
    assert resolve_mid("https://space.bilibili.com/7788/upload/video") == "7788"


def test_build_wbi_query_is_deterministic():
    params = {"mid": "1", "pn": 1}
    signed = sign_wbi_params(params, "abc", "def", timestamp=1700000000)
    assert signed["wts"] == 1700000000
    assert "w_rid" in signed
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_helpers.py -v`
Expected: FAIL because helper functions are incomplete

**Step 3: Write minimal implementation**

Implement `resolve_mid`, WBI key mixing, parameter signing, and output helpers.

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_helpers.py -v`
Expected: PASS

### Task 3: Implement crawler and exporters

**Files:**
- Modify: `src/bili_crawl/crawler.py`
- Modify: `src/bili_crawl/cli.py`
- Create: `output/.gitkeep`

**Step 1: Write the failing test**

```python
def test_write_csv_serializes_video_records(tmp_path):
    records = [VideoRecord(...)]
    write_csv(tmp_path / "videos.csv", records)
    assert "description" in (tmp_path / "videos.csv").read_text()
```

**Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli_helpers.py::test_write_csv_serializes_video_records -v`
Expected: FAIL because exporter is missing

**Step 3: Write minimal implementation**

Implement:
- Playwright persistent browser startup
- QR-login wait loop based on cookies
- Bilibili nav request for WBI keys
- Paged video-list fetch
- Record normalization
- JSON/CSV writers
- CLI argument parsing

**Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli_helpers.py -v`
Expected: PASS

### Task 4: Verify runtime behavior

**Files:**
- Modify: `README.md`

**Step 1: Install dependencies**

Run: `uv sync`
Expected: environment created successfully

**Step 2: Install browser runtime**

Run: `uv run playwright install chromium`
Expected: Chromium installed

**Step 3: Verify tests**

Run: `uv run pytest -v`
Expected: PASS

**Step 4: Smoke test CLI**

Run: `uv run python -m bili_crawl --help`
Expected: help text shows target, output, format, headless, and login timeout options

**Step 5: Manual validation**

Run:

```bash
uv run python -m bili_crawl https://space.bilibili.com/<MID>/upload/video --format both
```

Expected: browser opens, login can be completed by QR scan, output files are written under `output/`
