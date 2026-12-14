# Codex 用量悬浮窗 · Codex Usage Meter

Windows 上的本地 Codex 用量助手，附带可直接安装的 Codex Skill。

**MIT 免费开源。欢迎 [关注作者 nabuna936-web](https://github.com/nabuna936-web) 支持后续维护。关注完全自愿，使用无需关注或付款。**

需要安装指导、渠道适配或报表定制？查看 [定制服务](SERVICES.md)，通过 GitHub Issue 联系作者。

![模拟数据使用演示](docs/demo.gif)

[Windows 下载入口](https://github.com/nabuna936-web/codex-usage-meter/releases/latest) · [版本说明](RELEASE_NOTES.md) · [隐私说明](PRIVACY.md)

## Windows 下载版

在 Releases 页面下载 CodexMeter-v0.1.0-windows-x64.zip，完整解压，运行 CodexMeter.exe。保留 _internal 目录。无须安装 Python。
若尚未看到该文件，说明该版本尚未上传完成，请先使用下面的源码安装方式。

随时查看今日、本月和历史累计 Token，按输入、缓存命中、输出与模型单价估算人民币费用。支持悬浮窗、对话与轮次明细、7/30 天趋势、预算提醒、托盘及可选登录自启。

金额为 API 等价估算。仅凭本地日志无法得知充值余额、会员剩余额度或实际账单。预算是用户设置的提醒值，不能当作充值余额。

## 安装为 Skill

先安装 Windows Python 3.11，下载或克隆本仓库，进入仓库目录，用 PowerShell 运行。

~~~powershell
.\scripts\manage.ps1 -Action InstallSkill
~~~

默认安装到当前用户的 Codex skills 目录，也支持 CODEX_HOME。安装不会覆盖已有同名 Skill。

在 Codex 中使用以下提示词。

~~~text
使用 $codex-usage-meter 查看我的 Codex Token 用量，并打开悬浮窗。
~~~

也可以直接在当前仓库使用根目录 SKILL.md，无须复制整个开发工作区。

## 直接运行软件

~~~powershell
.\scripts\manage.ps1 -Action Setup
.\scripts\manage.ps1 -Action Launch
~~~

Setup 首次从包索引安装固定版本 PySide6。需要网络连接。此脚本不要求管理员权限，不自动创建启动项。执行策略不允许脚本时，可以在 Codex 中请求按 SKILL.md 完成安装，或使用以下命令运行源码。

~~~powershell
py -3.11 -m venv assets\app\.venv
.\assets\app\.venv\Scripts\python.exe -m pip install -r assets\app\requirements.txt
.\assets\app\.venv\Scripts\pythonw.exe assets\app\main.py
~~~

启动后可拖动窗口，箭头展开明细，齿轮修改汇率、单价、预算与登录自启。默认提醒金额为每月 100 元，可修改或关闭。减号隐藏到托盘，托盘右键退出。同一用户重复启动只唤回已有窗口。

如果这个用户已有旧版悬浮窗在运行，新版本会唤回旧版，测试新版前应从托盘退出旧版。

## 仅查用量，无须安装 Qt

~~~powershell
py -3.11 scripts\report.py
py -3.11 scripts\report.py --json
py -3.11 scripts\report.py --fx 7.0
~~~

--details 会在本地终端打印对话标题，请勿直接将其输出提交到公共仓库。
--codex-home 可以指定测试数据或另一个 Codex 数据目录。
命令行报告默认使用内置汇率快照，不读取已安装悬浮窗的自定义费率。需要对应渠道费用时，使用悬浮窗设置。

## 打包和验证

~~~powershell
.\scripts\manage.ps1 -Action Build
.\assets\app\.venv\Scripts\python.exe -m unittest discover -s assets\app -v
~~~

输出为 assets/app/dist/CodexMeter，发布时需要保留 _internal 目录。Windows 二进制在 Releases 中单独提供，发布包附带第三方许可及源码获取说明。

[实现说明](references/implementation.md)解释去重、历史汇总、估算及打包注意事项。
[隐私说明](PRIVACY.md)列出读取和写入范围。
[第三方许可](THIRD_PARTY_NOTICES.md)列出图标、Qt 和打包工具。
[MIT 许可证](LICENSE)允许使用、修改与商业分发，第三方依赖适用各自许可。
[变现方案](references/business.md)提供小规模付费验证建议。

## 当前边界

- Windows 桌面版，Python 源码目标版本 3.11。未做 macOS/Linux 悬浮窗。
- 只能统计本机保存下来的 Codex 数据。缺日志的旧记录可能只剩累计总量。
- 未知模型、缺少拆分的记录保留 Token，将费用标为未计价。
- 输入本来包含缓存 Token，推理已包含在输出中，累计会重复计算每次请求重新传入的上下文。
- 单价为随包快照，汇率可每天更新，实际费率请在设置中核对。
- 独立第三方工具，与 OpenAI 无隶属关系。

## 上传到 GitHub

此目录就是仓库内容。新建 GitHub 仓库后上传本目录内的源码，或将整个目录作为独立仓库推送。不要上传原始 Codex 数据目录、截图、配置、数据库、虚拟环境、构建缓存或个人使用报告。

本项目使用 MIT 许可证。公开源码不等同于已通过跨机器兼容性验证。
