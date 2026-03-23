import pytest

from bili_crawl import cli
from bili_crawl.cli import resolve_mid
from bili_crawl.crawler import VideoRecord, sign_wbi_params, write_csv


def test_resolve_mid_accepts_numeric_id() -> None:
    assert resolve_mid("123456") == "123456"


def test_resolve_mid_extracts_space_url_mid() -> None:
    assert resolve_mid("https://space.bilibili.com/7788/upload/video") == "7788"


def test_sign_wbi_params_is_deterministic() -> None:
    signed = sign_wbi_params(
        {"mid": "1", "pn": 1, "ps": 30, "keyword": "a(b)c"},
        "abcdefghijklmnopqrstuvwxyz1234567890ABCD",
        "EFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz12",
        timestamp=1700000000,
    )

    assert signed["wts"] == "1700000000"
    assert signed["w_rid"] == "6a6ff2ca5bc0fcd5a5dfda2258e90601"
    assert signed["keyword"] == "abc"


def test_write_csv_serializes_video_records(tmp_path) -> None:
    output_path = tmp_path / "videos.csv"
    write_csv(
        output_path,
        [
            VideoRecord(
                mid="7788",
                bvid="BV1xx411c7mD",
                title="sample title",
                description="sample description",
                publish_time="2026-03-23T16:00:00+08:00",
                length="03:21",
                url="https://www.bilibili.com/video/BV1xx411c7mD",
            )
        ],
    )

    content = output_path.read_text(encoding="utf-8")
    assert "description" in content
    assert "sample description" in content


def test_run_returns_readable_error_for_expected_runtime_failure(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_crawl(*args, **kwargs):
        raise RuntimeError("No saved login session found. Disable --headless for QR code login.")

    monkeypatch.setattr(cli, "crawl_creator_videos", fail_crawl)

    exit_code = cli.run(["2", "--headless"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "No saved login session found" in captured.err
