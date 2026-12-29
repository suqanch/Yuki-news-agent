# Install and run the crawler demo

[简体中文](DEMO_SETUP.zh-CN.md) · [Project README](../../README.md)

These commands use Bash on macOS or Linux. You need Git and network access for dependency installation and live collection. The demo uses Python 3.12 in the project's own virtual environment.

## 1. Install uv

On macOS with Homebrew, install Git and uv.

```bash
brew install git uv
uv --version
```

On macOS or Linux without Homebrew, use the official uv installer.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

[Official uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/)

## 2. Get the project

If Git is missing on macOS, run `xcode-select --install` and complete the installer. On Debian or Ubuntu, run `sudo apt-get update` and `sudo apt-get install git curl`.

```bash
git --version
git clone https://github.com/suqanch/Yuki-news-agent.git
cd Yuki-news-agent/undp-crawler
```

If you already have the repository, open its `undp-crawler` directory instead. Use a checkout containing `demo.sh` and `requirements.txt`.

## 3. Set up Python and install dependencies

```bash
uv python install 3.12
uv venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python --version
./demo.sh --help
```

If the project already has a working Python 3.12 `.venv`, skip the environment creation step and run the dependency installation again. The script uses `.venv/bin/python` directly, so shell activation is optional. [Python installation](https://docs.astral.sh/uv/guides/install-python/) · [uv virtual environments](https://docs.astral.sh/uv/pip/environments/)

If your network requires a proxy, set the HTTP and HTTPS proxy variables for the proxy you already use, before running the demo. For example, if your proxy is already listening on port 7897:

```bash
export http_proxy=http://127.0.0.1:7897
export https_proxy=http://127.0.0.1:7897
```

## 4. Run the demo

```bash
# English display (default), all configured collectors
./demo.sh

# Chinese display
./demo.sh --lang zh

# Quick smoke test with one source, no live redraw or color
./demo.sh --source parliament --no-live --no-color
```

If the shell reports a permission error for the script, run `bash ./demo.sh` with the same options. The demo collects the latest 48 hours in the Asia/Bishkek time zone. Source restrictions and publication dates can affect the number of records.

## 5. Find and verify the output

The final screen shows the archive path, validation result and location of `run.log`. Each execution creates a separate directory under `data/demo/`. The display language changes the interface and the ZIP's guide. Article text remains in its original language.

The following commands run once in a fresh location and verify the resulting ZIP.

```bash
run_root="$(mktemp -d)"
./demo.sh --source parliament --no-live --no-color --output-root "$run_root"
zip_path="$(find "$run_root" -name 'undp_articles_48h.zip' -print -quit)"
test -n "$zip_path" && .venv/bin/python -B main.py --validate-zip "$zip_path"
```
