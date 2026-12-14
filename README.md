# Codex 用量悬浮窗 · Codex Usage Meter

Windows Codex Token 统计、人民币费用估算与可选 CCTQ 平台网页账单同步，附中文 Skill。

**费用说明已更正：默认金额是本机估算，不能当作实扣或余额。CC Switch 是配置切换工具，不决定模型费率；“用了 CC Switch”不等于“用了中转”，也不代表盗版。**

**MIT 免费开源。欢迎[关注作者 nabuna936-web](https://github.com/nabuna936-web)，关注完全自愿，使用无需付费。** 需要安装、其他渠道适配或 Skill 定制？[咨询服务](SERVICES.md)。

[下载最新版](https://github.com/nabuna936-web/codex-usage-meter/releases/latest) · [完整渠道教程](references/channels.md) · [更新说明](RELEASE_NOTES.md) · [隐私](PRIVACY.md)

## 先确认你用的是哪一种

| 使用方式 | 在哪里付费、看实扣 | 本工具怎样显示 |
|---|---|---|
| OpenAI 官方 API 直连 | OpenAI API 平台的 Billing、Usage | 本机 Token 与按公开单价估算；没有自动绑定官方账单 |
| CC Switch 配官方 API | 同上，CC Switch 只是切换配置 | 与官方直连相同；不因 CC Switch 另算费用 |
| CC Switch 配第三方中转 | 对应中转站的账单、余额与分组价格 | 默认估算可能相差很大；CCTQ 可选择网页同步 |
| ChatGPT 账号登录使用 Codex | 对应订阅及产品额度页面 | 本机 Token 可统计；API 等价估算不是会员实际收费或剩余额度 |

第三方中转有自己的费率、分组、折扣和统计范围。不要把官方美元价换算的人民币金额当作中转实扣，也不要用一个固定比例去凑账单。是否购买官方订阅，与是否通过 CC Switch 切换配置是两回事。

## 下载与启动

下载 Release 中的 `CodexMeter-v0.2.0-windows-x64.zip`，完整解压后运行 `CodexMeter.exe`，保留 `_internal`。无需安装 Python。更新前从托盘退出旧版，解压到新目录；不要只替换 exe。

旧版 v0.1.0 仅有估算功能。其演示里的人民币金额为合成数据的 API 估算，不是平台实扣。下面旧演示仅展示操作与本机统计界面：

![旧版合成演示，人民币金额为估算](docs/demo.gif)

## 教程一：官方直连或 CC Switch 配官方 API

1. 在官方 API 平台确认组织、项目、模型与实际价格。充值与账单在 OpenAI 平台处理，本工具不充值。
2. 打开浮窗，齿轮内核对模型单价和 USD/CNY 汇率；未知模型不会默认按免费计算。
3. 今日、本月、累计切换的是本机 Codex 日志范围，详情包含对话、轮次与趋势。
4. 实际扣费仍以官方 Usage/Billing 为准；本机日志可能不完整，API 估算不能代替账单。

如果是 ChatGPT 账号登录的 Codex，不需要为这个浮窗专门充值 API。官方 API 余额与 ChatGPT/Codex 订阅额度分别管理。

## 教程二：CC Switch 配 CCTQ 中转

1. 先在 CC Switch 确认当前启用的供应商确实是 CCTQ；不要公开配置截图里的 API Key。
2. 浮窗齿轮 → **登录并绑定网页**。这会打开独立的“绑定 CCTQ 账单”窗口，不共享 Chrome、Edge 或 Codex 内置浏览器的登录状态。
3. 在这个专用窗口登录实际消费的账号，打开概览，核对累计消费、近24小时消费和余额。若登录用了验证码或安全验证，由你在窗口里完成。
4. 点击顶部 **确认绑定当前账号**。看到“已读取”及正确金额后，关闭这个绑定窗口即可；关闭它只收起网页，不退出浮窗。
5. 浮窗主金额变为 **CCTQ 累计 · 网页**，下方显示平台24小时消费、余额和读取时间。绑定窗口收起后每60秒重新加载；网络或登录异常会提示，超过2分钟标为旧读数。

**CCTQ 累计是整个账号的历史消费，不随“今日/本月/累计”按钮变化。这些按钮仅筛选本机 Token 与本机估算明细。** 平台近24小时也不等于北京时间今日。不同设备、其他客户端、其他 API Key 的消费可能包含在平台账号总数里。

绑定读取的是网页已经显示的人民币金额，不再对该金额套用官方模型价格或汇率；网页自身仍可能延迟，不是逐秒或请求级对账。预算提醒与详情中的金额仍是本机估算。

再次打开绑定窗口会暂停同步，核对账号后重新确认，避免切换账号后混用数据。设置中可停止同步；停止同步不会自动退出网站账号。如需退出登录，请在专用网页内操作。

其他中转暂不支持自动绑定。可配置自定义费率做估算，但不能据此声称与平台实扣一致。

## 安装为 Codex Skill

源码方式需要 Windows Python 3.11。在仓库目录运行：

```powershell
.\scripts\manage.ps1 -Action InstallSkill
```

默认安装到用户的 Codex skills 目录，支持 CODEX_HOME，拒绝覆盖已有同名目录。旧 Skill 更新前先备份并比较本地修改，再替换本产品文件，不删除其他 Skill。

可在 Codex 中说：

```text
使用 $codex-usage-meter 打开悬浮窗。我使用 CC Switch 配 CCTQ，请引导我绑定网页账单，保留本机 Token 统计。
```

## 源码运行与验证

```powershell
.\scripts\manage.ps1 -Action Setup
.\scripts\manage.ps1 -Action Launch
.\assets\app\.venv\Scripts\python.exe -m unittest discover -s assets\app -v
```

Setup 下载匹配版本的 PySide6 Essentials 与 Addons（含网页组件），体积比旧版大。不需要管理员权限，不自动启用登录自启。减号隐藏到托盘，托盘右键退出。

只查本机用量、无需网页和 Qt：

```powershell
py -3.11 scripts\report.py
py -3.11 scripts\report.py --json
```

命令行报告不连接平台账单，不读取 GUI 自定义价格；`--details` 包含本地对话标题，勿公开其输出。

## 数据与限制

默认只读本机 Codex 日志和元数据，不读 auth.json、密码或 API Key；本机数据不上传给作者。可选网页绑定的登录会话和缓存保存在本机应用目录，由网站正常处理登录访问，不读取其他浏览器 Cookie。

本项目是独立第三方工具，与 OpenAI、CC Switch、CCTQ 均无隶属或背书关系。网页结构变化、登录失效、平台统计延迟都可能影响同步；失败时保留旧读数并标识，不冒充新账单。

[实现说明](references/implementation.md) · [渠道教程与排查](references/channels.md) · [第三方许可](THIRD_PARTY_NOTICES.md) · [MIT](LICENSE)
