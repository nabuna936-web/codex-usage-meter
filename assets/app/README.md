# Codex 用量悬浮窗

双击桌面的「Codex 用量悬浮窗」即可打开。再次启动会唤回已有窗口。拖动标题栏可以移动，位置会保存。

- 「今日」「本月」「累计」按北京时间切换统计范围。数据来自这台电脑的 Codex，每 4 秒读取一次新增记录。模型完成请求并写入日志后，数字才会变化。
- 右上角向下箭头展开详情。趋势图单独选择最近 7 天或 30 天。点对话行可以查看选定时段内各轮请求的用量，悬停在行上可查看输入、缓存命中、输出和金额。子任务按独立会话列出。
- 在齿轮里设置每月提醒金额、汇率和模型单价。默认月预算 100 元，达到时发送系统托盘通知并在界面提示。预算只用于提醒，不限制消费。Windows 通知设置可能影响弹窗。
- 减号可隐藏到托盘。单击托盘图标切换显示，右键可退出。登录自启可以在齿轮里关闭。

## 统计范围

只读本机 Codex 的 sessions、archived_sessions、session_index.jsonl 和 state_*.sqlite。用相邻累计量的差计算消耗，排除重复统计。同一会话在模型切换前后的请求各按其模型计价。输入包含缓存，输出包含推理，二者分别只计一次。上下文被多次传入时会反复产生输入，Token 累计数可能远高于当前对话的上下文长度。

有些旧会话只剩总数。它们仅计入「累计」，不分配到某天或某个模型，也不凭空推算费用。缺少可靠单价的 Token 同样不参与金额计算。无法统计未保存在本机的记录。程序不会上传聊天或用量，汇率自动更新只查询 USD/CNY。

## 金额口径

金额是按当前单价与汇率换算的 API 等价估算。会员费、积分、第三方渠道实扣或优惠可能不同。单价修改会重算历史。每次按未缓存输入、命中缓存、输出分别乘以每百万 Token 的美元单价，相加后除以一百万，再乘人民币汇率。适用长上下文费率的模型按单次输入超过 272,000 Token 计算加价。

- [OpenAI 标准 API 价格](https://developers.openai.com/api/docs/pricing/)使用 2026-12-15 的快照，未收录的模型可在设置中填写。
- [Frankfurter 汇率](https://api.frankfurter.dev/v1/latest?base=USD&symbols=CNY)每天查询，失败时沿用最近一次报价并于一小时后重试。也可在设置中改为手动汇率。
- 本地偏好保存在 %LOCALAPPDATA%\CodexUsageMeter\preferences.json。程序位于 %LOCALAPPDATA%\Programs\CodexMeter。需要移除时先在设置中关掉登录自启，再从托盘退出，删除上述两个专用文件夹和桌面快捷方式即可。

## 从源码运行

本目录使用 Python 3.11、PySide6-Essentials / Addons 6.10.2、PyInstaller 6.22.3。图标来自 lucide-static 1.91.0，许可见 LICENSE。调试时先退出已运行的桌面版，在本目录使用以下 PowerShell 命令。

~~~powershell
& .\.venv\Scripts\python.exe main.py
& .\.venv\Scripts\python.exe -m unittest discover -v
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm CodexMeter.spec
~~~

打包输出位于 dist\CodexMeter，程序依赖同目录的 _internal。

## CCTQ 网页账单同步

齿轮 → 登录并绑定网页，在专用浏览器登录实际消费的账号，核对金额后点击“确认绑定当前账号”。关闭此网页窗口后每60秒重新加载；显示网页读取时间，超过2分钟或加载失败标记旧读数，不用估算金额冒充账单。需要重新登录时重新打开绑定窗口。打开绑定窗口会暂停绑定，以免切换账号后混用数据，确认后恢复。

绑定后主金额为整个 CCTQ 账号的累计消费，不随“今日/本月/累计”的本机 Token 筛选变化。下方显示平台近24小时消费、余额与读取时间；详情列表及预算提醒仍为本机估算，不能与账号账单直接逐项等同。平台页面自身可能有统计延迟，不保证逐秒同步。

网页组件只解析概览中明确标注的人民币字段；不读取密码或 API Key，不导入 Chrome Cookie，也不调用充值或支付接口。登录会话和浏览器缓存仅保存在 %LOCALAPPDATA%\CodexUsageMeter\cctq-browser 与 cctq-browser-cache，勿打包分享这两个目录。停止同步不等于网站退出登录，需在专用网页内退出账号。

源码运行此功能需匹配版本的 PySide6-Essentials 和 PySide6-Addons 6.10.2。
