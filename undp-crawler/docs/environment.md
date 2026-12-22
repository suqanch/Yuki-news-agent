# Scrapling 版本与浏览器验证

## 本机实测

项目根目录为 `/Users/mileshe/Desktop/Yuki-联合国/Agent项目/undp-crawler`。用明确的解释器路径运行，避免混用 shell 环境。

| 解释器 | Python | Scrapling |
|---|---|---|
| `.venv/bin/python` | 3.12.6 | 0.5.4 |
| Homebrew python3 | 3.13.2 | 未找到 |
| /usr/bin/python3 | 3.9.6 | 未找到 |
| /opt/anaconda3/bin/python | 3.12.2 | 未找到 |

包加载自 `.venv/lib/python3.12/site-packages/scrapling/__init__.py`。实际导入旧类抛出 ImportError。检索此安装包全部 Python 源文件未发现 DynamicFetcher。fetchers 的 __all__ 中逐项验证了九个类，分别为 Fetcher、AsyncFetcher、FetcherSession、ProxyRotator、StealthyFetcher、StealthySession、AsyncStealthySession、RemoteSession、AsyncRemoteSession。模块的自定义 dir() 没列出 ProxyRotator，仍可直接导入。

## 官方依据

[0.4.15 导出源码](https://github.com/D4Vinci/Scrapling/blob/v0.4.15/scrapling/fetchers/__init__.py) 同时提供 DynamicFetcher 和 StealthyFetcher。[官方迁移指南](https://scrapling.readthedocs.io/en/latest/migrating-to-v0.5.html) 和 [0.5.4 对应版本指南](https://github.com/D4Vinci/Scrapling/blob/v0.5.4/docs/migrating-to-v0.5.md) 要求从 0.5 起将旧入口替换为 StealthyFetcher。[0.5.4 导出源码](https://github.com/D4Vinci/Scrapling/blob/v0.5.4/scrapling/fetchers/__init__.py) 与本机一致。[0.5.4 发布说明](https://github.com/D4Vinci/Scrapling/releases/tag/v0.5.4) 说明默认等待 DOMContentLoaded，动态数据需显式等待目标节点。

曾经在其他终端导入成功的具体解释器和版本缺乏记录，不能据此还原。

## 可重复验证

运行 `.venv/bin/python test-env.py` 只核查导入。加上 `--browser` 时使用已有 Chrome 和 Scrapling 的浏览器接口。未增设独立 Playwright 依赖。

1. 从 scrapling.fetchers 成功导入 StealthyFetcher，定义位于 fetchers/stealth_chrome.py。
2. 导航前 page_setup 回调取得打开的页面，确认浏览器已启动。
3. 仅监听本机回环地址的临时 HTTP 服务返回 200。原响应没有目标元素，浏览器在 150 毫秒后执行脚本创建节点，显式等待 #complete 后提取到 42。

这项测试验证本机浏览器渲染，不验证外部网站连通性。正式采集未增加浏览器步骤。
