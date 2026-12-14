# 第三方组件

本仓库自身源码的授权状态见 SOURCE_LICENSE.md。以下组件分别适用其自身许可。

## Lucide 图标

assets/app/icons 中的图标及派生应用图标使用 Lucide，版本 1.91.0。
版权归 Lucide Icons and Contributors，部分源于 Feather。
完整 ISC 与相关 MIT 文本保存在 assets/app/LICENSE，发布包含这些图标的程序时需要保留该声明。

https://lucide.dev/license

## PySide6 / Qt

Python GUI 依赖 PySide6-Essentials 6.12.1 及其依赖。
Qt for Python 有社区许可与商业许可路线，分发时需要按具体组件确认适用的 LGPL/GPL/商业条款。

https://doc.qt.io/qtforpython-6/licenses.html
https://doc.qt.io/qt-6/licensing.html

当前源码包使用 pip 安装，不附带 Qt 二进制。
源码包中默认的 onedir 打包方式保留动态库文件。
收费或发布 exe 时，应保留随依赖提供的许可文本、必要声明及适用的源码获取或替换机制，并核对实际模块的许可证。动态链接本身不能代替履行全部分发义务。未在本包中完成法律审核。

## PyInstaller

构建使用 PyInstaller 6.22.3。许可含商业应用分发的 bootloader 例外，具体以使用版本的官方许可为准。

https://pyinstaller.org/en/stable/license.html

## Python

运行环境 Python 3.11 使用其自身许可。

https://docs.python.org/3/license.html

## 汇率服务

自动汇率来自 Frankfurter 公共接口。使用和展示时遵循其服务与底层数据来源要求。

https://frankfurter.dev/

