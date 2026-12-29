# 爬虫演示安装与运行指南

[English](DEMO_SETUP.md) · [项目 README](../../README.zh-CN.md)

以下命令用于 macOS 或 Linux 的 Bash 终端。需要 Git，以及用于安装依赖和实时采集的网络连接。项目在独立虚拟环境中使用 Python 3.12。

## 1. 安装 uv

macOS 已装 Homebrew 时，可以一起安装 Git 和 uv。

```bash
brew install git uv
uv --version
```

macOS 或 Linux 没有 Homebrew 时，可用 uv 官方安装脚本。

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

[uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/)

## 2. 获取项目

如果 macOS 上缺少 Git，运行 `xcode-select --install` 并完成安装。Debian 或 Ubuntu 可以运行 `sudo apt-get update` 和 `sudo apt-get install git curl`。

```bash
git --version
git clone https://github.com/suqanch/Yuki-news-agent.git
cd Yuki-news-agent/undp-crawler
```

已有仓库时，直接进入现有项目的 `undp-crawler` 目录。请确认当前版本包含 `demo.sh` 和 `requirements.txt`。

## 3. 创建 Python 环境并安装依赖

```bash
uv python install 3.12
uv venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python --version
./demo.sh --help
```

若项目已有可用的 Python 3.12 `.venv`，跳过创建环境，直接安装依赖。脚本会直接使用 `.venv/bin/python`，激活虚拟环境是可选步骤。[Python 安装说明](https://docs.astral.sh/uv/guides/install-python/) · [uv 虚拟环境说明](https://docs.astral.sh/uv/pip/environments/)

如果网络需要代理，运行演示前在当前终端设置你已经使用的 HTTP 和 HTTPS 代理。例如已有代理监听本机 7897 端口时：

```bash
export http_proxy=http://127.0.0.1:7897
export https_proxy=http://127.0.0.1:7897
```

## 4. 启动演示

```bash
# 默认英文界面，运行所有已接入的来源
./demo.sh

# 中文界面
./demo.sh --lang zh

# 只试跑议会来源，关闭颜色和动态刷新
./demo.sh --source parliament --no-live --no-color
```

如果终端提示没有执行权限，可用 `bash ./demo.sh` 加相同参数。演示按 Asia/Bishkek 时间采集最近 48 小时，来源访问规则和文章发布日期都会影响实际数量。

## 5. 找到并验证产物

运行完成后，终端会打印 ZIP 路径、校验结果和 `run.log` 位置。每次运行都会在 `data/demo/` 下建立独立目录。展示语言会切换终端界面和 ZIP 内的说明，文章保留发布者原文。

以下命令会在临时目录中试跑一次，再验证生成的 ZIP。

```bash
run_root="$(mktemp -d)"
./demo.sh --source parliament --no-live --no-color --output-root "$run_root"
zip_path="$(find "$run_root" -name 'undp_articles_48h.zip' -print -quit)"
test -n "$zip_path" && .venv/bin/python -B main.py --validate-zip "$zip_path"
```
