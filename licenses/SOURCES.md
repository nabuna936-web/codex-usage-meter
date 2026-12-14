# 第三方源码与替换

此项目的应用源码采用 MIT。Windows 包动态使用 Qt / PySide6 / Shiboken6，其开源许可独立适用。
作者未修改这些第三方库。对应依赖源码可从以下官方版本路径获取。

- PySide6 / Shiboken6 6.10.2
  https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.10.2-src/pyside-setup-everywhere-src-6.10.2.tar.xz
- QtBase 6.10.2，涵盖 Core、Gui、Widgets、Network
  https://download.qt.io/official_releases/qt/6.10/6.10.2/submodules/qtbase-everywhere-src-6.10.2.tar.xz
- QtSvg 6.10.2
  https://download.qt.io/official_releases/qt/6.10/6.10.2/submodules/qtsvg-everywhere-src-6.10.2.tar.xz

Qt 归档索引 https://download.qt.io/archive/qt/
Qt for Python 索引 https://download.qt.io/official_releases/QtForPython/

本包采用动态 onedir 分发。Qt DLL 和 Python 扩展位于 _internal/PySide6、_internal/shiboken6。用户可用 ABI 兼容版本替换这些文件，或使用仓库源码与修改版依赖自行重新构建。程序没有校验库签名、禁止替换库或限制为调试这些库进行逆向工程。

构建步骤见仓库 README 与 assets/app/CodexMeter.spec。
重新分发时保留各依赖许可。LGPL-3.0、GPL-3.0 与 GPL-2.0 文本附在本目录，PySide6 / Shiboken6 可选择 LGPL-3.0 作为适用路线。它们的商业许可提示文件同时按上游原样保留，不表示本项目取得商业授权，也不改变其元数据中的 LGPL 选项。

Python 的许可和 Windows 运行库附加条款见 Python-LICENSE.txt。其他随包依赖的许可文本和元数据按上游目录保留。

网页组件及其 Chromium 依赖对应 QtWebEngine 6.10.2 源码：
https://download.qt.io/official_releases/qt/6.10/6.10.2/submodules/qtwebengine-everywhere-src-6.10.2.tar.xz
Qt WebChannel、QML/Quick 与定位模块可在同一 submodules 官方索引按随包版本获取；第三方归属见 THIRD_PARTY_NOTICES.md。
