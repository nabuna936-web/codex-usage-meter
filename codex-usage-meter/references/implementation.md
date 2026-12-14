# 实现和维护

## 文件入口

assets/app/main.py 为悬浮窗入口，usage.py 为采集器，pricing.py 为纯计价和汇率，meter_core.py 为汇总与 Windows 偏好。widgets.py、details.py、options.py、trend.py 为 Qt UI。

scripts/report.py 是标准库命令行入口，不依赖 Qt 或 Windows 注册表，不读取 GUI 偏好。scripts/manage.ps1 只负责构建环境、启动、打包和复制 Skill。

## 采集不变量

采集器逐行读取 JSONL，在同一进程内保留读取位置。未完成换行的记录等待下一次扫描。累计量相同的 token_count 不重复计费。

每个文件以首条 session_meta 的会话 ID 为准，避免子任务拷贝父历史后替换身份。由父任务 turn 集合排除继承记录。归档时同会话的重复文件不重复累计。

数据库总数大于可恢复请求时，差额标为 summary=True，计入历史累计，排除日/月趋势和费用。会话标题仅用短标题，不缓存完整用户消息。所有数据库打开为只读。

## 计价

每百万 Token 美元单价顺序为普通输入、缓存输入、输出。
USD = ((input - cached) × input_price + cached × cached_price + output × output_price) / 1,000,000。
CNY = USD × 当前 USD/CNY 汇率。reasoning 已包含在 output，不额外相加。

pricing.py 的表和长上下文规则是版本快照，发布时需核对。对于适用的模型，当前实现按单次输入超过 272,000 Token 时对输入费用乘 2、输出费用乘 1.5。不能按累计用量触发长上下文费用。未知、无效、缺拆分记录返回 None。

长上下文、服务层级、地区费率和渠道折扣可能改变实际费用。自定义费率覆盖默认值，GUI 的所有历史估算会随当前设置重算，并非历史账单。

## 打包与依赖

PyInstaller 的 spec 排除 PATH 中容易误收集的 icuuc.dll 与 icudt78.dll，避免与 Windows ICU 冲突。这是现有环境下的兼容性处理，不是修改系统 DLL。发布前在目标 Windows 版本上测试导入 QtCore 以及汇率联网。

发行 onedir 全目录，不能只发送 exe。Qt 依赖许可见仓库第三方声明。

## 测试

~~~powershell
py -3.11 -m unittest discover -s assets\app -v
~~~

核心测试覆盖缓存去重、子任务继承、跨天、尾部未完成写入、缺日志汇总、自定义单价、长上下文和汇率异常。GUI 测试应确认展开收起、列表、预算、托盘、单实例与多显示器位置。

## 限制

usage.py 只使用 Codex 的本地存储结构，没有稳定的官方计费用量接口保证。版本变动时先读取样本结构并添加最小修复。不要修改原始记录来让测试或计价通过。

