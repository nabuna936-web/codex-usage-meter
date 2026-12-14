# 第三方组件

本仓库自身源码的授权状态见 SOURCE_LICENSE.md。以下组件分别适用其自身许可。

## Lucide 图标

assets/app/icons 中的图标及派生应用图标使用 Lucide，版本 1.91.0。
版权归 Lucide Icons and Contributors，部分源于 Feather。
完整 ISC 与相关 MIT 文本保存在 assets/app/LICENSE，发布包含这些图标的程序时需要保留该声明。

https://lucide.dev/license

## PySide6 / Qt

Python GUI 依赖 PySide6-Essentials / PySide6-Addons 6.10.2 及其依赖。
Qt for Python 有社区许可与商业许可路线，分发时需要按具体组件确认适用的 LGPL/GPL/商业条款。

https://doc.qt.io/qtforpython-6/licenses.html
https://doc.qt.io/qt-6/licensing.html

源码安装使用 pip 获取依赖，Windows 下载版包含动态库及上游许可证和元数据。
默认 onedir 打包方式保留可替换的动态库，应用源码同时附在下载包中。
库版本源码链接与替换说明见 licenses/SOURCES.md。LGPL/GPL 文本随包提供。本应用采用 MIT，Qt/PySide6 依赖可适用其 LGPL 路线。重新分发时应继续保留相应许可和声明。

## PyInstaller

构建使用 PyInstaller 6.22.3。许可含商业应用分发的 bootloader 例外，具体以使用版本的官方许可为准。

https://pyinstaller.org/en/stable/license.html

## Python

运行环境 Python 3.11 使用其自身许可。

https://docs.python.org/3/license.html

## 汇率服务

自动汇率来自 Frankfurter 公共接口。使用和展示时遵循其服务与底层数据来源要求。

https://frankfurter.dev/

## Qt WebEngine / Chromium

可选 CCTQ 网页窗口通过 Qt WebEngine 使用 Chromium。其第三方组件采用各自许可，官方归属说明见 https://doc.qt.io/qt-6/qtwebengine-3rdparty.html 。随包保留上游许可证和资源；这些依赖不由本项目的 MIT 许可替代。
