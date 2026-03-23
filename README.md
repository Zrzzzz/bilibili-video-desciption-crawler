# bilibili-video-desciption-crawler

A Playwright-based crawler for exporting all video descriptions from a Bilibili uploader, with QR-code login support and `uv`-based dependency management.

## Features

- 支持首次打开浏览器后扫码登录 Bilibili
- 复用 Playwright 持久化登录态，后续可直接运行
- 抓取指定 UP 主全部视频的标题、简介、发布时间、时长和链接
- 支持导出为 `JSON`、`CSV` 或同时导出
- 使用 `uv` 管理依赖，开箱即用

## Requirements

- Python 3.10+
- `uv`

## Setup

```bash
uv sync --group dev
uv run playwright install chromium
```

首次运行时程序会打开 Chromium，并允许你扫码登录。登录态会保存在 `.playwright/bilibili/`，后续可直接复用。

## Usage

传入 UP 主主页链接：

```bash
uv run python -m bili_crawl https://space.bilibili.com/<MID>/upload/video --format both
```

也可以直接传数字 UID：

```bash
uv run python -m bili_crawl <MID> --format json
```

常用参数：

```bash
uv run python -m bili_crawl <MID> \
  --format both \
  --output output/my-up-videos \
  --user-data-dir .playwright/bilibili \
  --login-timeout 300
```

查看完整帮助：

```bash
uv run python -m bili_crawl --help
```

## Output

默认输出到 `output/<mid>-videos.json`。如果使用 `--format both`，会同时生成：

- `output/<mid>-videos.json`
- `output/<mid>-videos.csv`

每条记录包含以下字段：

- `mid`
- `bvid`
- `title`
- `description`
- `publish_time`
- `length`
- `url`

## Notes

- 首次扫码登录时不要加 `--headless`
- 若已保存登录态，可加 `--headless` 后台运行
- 登录信息保存在本地 Playwright 用户目录中，请勿提交到仓库
- 当前实现通过 Playwright 保存登录态，再调用 B 站视频列表接口抓取分页数据；如果 B 站后续调整接口签名逻辑，需要同步更新 WBI 签名部分
- 使用本项目时请遵守 Bilibili 的服务条款与相关法律法规

## Development

```bash
uv run --group dev pytest -q
```

## License

MIT. See `LICENSE`.
