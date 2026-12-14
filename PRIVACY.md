# 隐私说明

工具在用户电脑上处理本机 Codex 用量，不使用开发者服务器，不收集遥测。

## 读取

- 默认读取 CODEX_HOME，未设置时读取用户目录 .codex。
- 从 sessions、archived_sessions 中读取用量和模型字段。
- 从 session_index.jsonl 读取会话短标题，从 state_*.sqlite 只读查询线程元数据和历史 Token 总数。
- 日志行在解析时会经过进程内存。应用没有必要读取 auth.json、API Key 或完整配置。
- 悬浮窗本地显示短标题。分享截图或带 --details 的报告前，请自行检查是否包含私人内容。

## 写入

悬浮窗偏好和单实例锁保存在 %LOCALAPPDATA%\CodexUsageMeter。偏好包括预算、汇率、单价覆盖和窗口位置，不复制会话内容。

用户启用登录自启时，写入当前用户注册表 HKCU\Software\Microsoft\Windows\CurrentVersion\Run 中的 CodexUsageMeter 项。可在设置中关闭。安装脚本本身不设置自启。

## 网络

首次 Setup 和 Build 使用 pip 下载依赖，连接相应包索引。
悬浮窗开启自动汇率后访问 https://api.frankfurter.dev/v1/latest?base=USD&symbols=CNY，不附加用量、对话、账号信息。请求服务可见正常网络请求的 IP、时间等连接信息。
点击“官方价格”会在浏览器打开 OpenAI 价目表。

scripts/report.py 无网络访问。通过 GitHub 下载和安装不代表同意上传自己的 Codex 数据。

## 移除

从托盘退出前，在设置中关闭登录自启。
删除 Skill 时只删除相应的 codex-usage-meter 专用目录。
删除 %LOCALAPPDATA%\CodexUsageMeter 可清理偏好。
如果自行复制了打包程序，删除该工具专用安装目录及对应快捷方式。上述操作不会删除 Codex 聊天记录。

## 可选 CCTQ 绑定

用户主动在专用网页登录并确认后，访问 https://www.cctq.ai/dashboard/overview，每60秒加载网页显示的消费和余额。登录会话与缓存保存在本机应用目录 cctq-browser 与 cctq-browser-cache，不读 Chrome Cookie、密码或密钥，不传给作者。网站正常接收用户登录及访问请求。本机 Codex 日志不发往此网站。停止同步后可在网页退出登录清理会话。
