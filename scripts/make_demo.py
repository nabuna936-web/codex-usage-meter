"""Render real UI states using synthetic data only; no session collection or network."""
import argparse
from datetime import datetime, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "assets" / "app"))
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from PIL import Image, ImageDraw, ImageFont
from main import Meter
from meter_core import Report
from usage import Entry

GREEN = "#087A62"


def font(size, bold=False):
    windows = Path("C:/Windows/Fonts")
    return ImageFont.truetype(str(windows/("msyhbd.ttc" if bold else "msyh.ttc")), size)


def make_demo(destination):
    destination.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    win = Meter(test=True)
    # Replace actual preferences before rendering. No Collector.scan is called.
    win.p.clear()
    win.p.update(fx=7.0, fx_date="2026-12-15", automatic=False, checked="",
                 budget=100., period=0, alert="", pos=[], overrides={}, days=7)
    now = datetime(2026, 12, 15, 14, 30)
    names = ["制作个人介绍网页", "添加客户搜索", "修复预约时间冲突", "整理交付说明"]
    entries = []
    for day in range(7):
        for j in range(4):
            amount = (10000 + day * 1000 + j * 2200) * (5 if day == 0 else 1)
            inp = amount
            out = 1100 + j * 270
            stamp = now - timedelta(days=day, minutes=j*36)
            entries.append(Entry(stamp, "demo-"+str(j), names[j], "gpt-6.2-sol",
                                 f"round-{day}-{j}", inp, inp//2, out, inp+out))
    win.entries = entries
    win.synced = now
    win.report = Report(entries, win.p, now.date())
    win.period.buttons[0].setChecked(True)
    win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    win.display('small')
    win.show()

    def canvas(title, subtitle, step, mode):
        QTest.qWait(100)
        win.render()
        qimage = win.grab().toImage().convertToFormat(__import__('PySide6.QtGui', fromlist=['QImage']).QImage.Format.Format_RGBA8888)
        image = Image.frombytes("RGBA", (qimage.width(), qimage.height()), bytes(qimage.bits()), "raw", "RGBA", qimage.bytesPerLine())
        image.thumbnail((580, 650), Image.Resampling.LANCZOS)
        frame = Image.new("RGB", (1100, 740), "#EFF6F2")
        draw = ImageDraw.Draw(frame)
        draw.text((46, 42), "CODEX USAGE METER", font=font(16, True), fill=GREEN)
        draw.text((46, 130), title, font=font(32, True), fill="#142D28", spacing=14)
        draw.text((48, 292), subtitle, font=font(17), fill="#506D61", spacing=12)
        draw.rounded_rectangle((46, 490, 370, 544), radius=12, fill="#D7ECE3")
        draw.text((63, 504), step, font=font(15, True), fill=GREEN)
        draw.text((48, 588), "MIT 免费开源 · 定制服务", font=font(16, True), fill="#142D28")
        draw.text((48, 620), "欢迎关注 nabuna936-web", font=font(16), fill=GREEN)
        draw.text((48, 678), "演示使用模拟数据 · 金额为估算", font=font(13), fill="#6C8176")
        x = 460 + (600-image.width)//2
        y = 30 + (660-image.height)//2
        frame.paste(image, (x, y), image)
        draw.text((850, 696), mode, font=font(12), fill="#6C8176")
        return frame

    frames = []
    frames.append(canvas("消耗多少\n随时看见", "桌面小窗显示 Token\n和人民币费用估算", "01  查看今日用量", "Windows · v0.1.0"))
    win.display('detail')
    frames.append(canvas("展开明细\n了解消耗", "输入、缓存、输出分开统计\n查看 7 天与 30 天趋势", "02  展开用量面板", "模拟数据"))
    win.details.tabs.buttons[1].click()
    frames.append(canvas("按模型查看\n费用更清楚", "按对话和模型汇总\n金额按当前费率估算", "03  切换模型统计", "模拟数据"))
    win.details.tabs.buttons[0].click()
    win.details.drill('demo-0')
    frames.append(canvas("点开对话\n查看每轮", "定位消耗较高的请求\n帮助安排后续任务", "04  查看对话轮次", "模拟数据"))
    win.settings()
    # Replace the only platform-derived setting before rendering.
    win.options.start.setChecked(False)
    frames.append(canvas("设好预算\n欢迎关注", "支持手动渠道费率与汇率\n月预算提醒，可随时关闭", "05  齿轮中调整设置", "MIT 免费开源"))
    frames[1].save(destination/"overview.png", optimize=True)
    frames[4].save(destination/"settings.png", optimize=True)
    frames[0].save(destination/"demo.gif", save_all=True, append_images=frames[1:],
                   duration=[2600, 3400, 3000, 3000, 3400], loop=0, optimize=True)
    win.shutdown()
    return frames


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, default=ROOT/"docs")
    p.add_argument("--mp4", action="store_true", help="Also create a step-by-step MP4, using imageio-ffmpeg.")
    args = p.parse_args()
    frames = make_demo(args.output)
    if args.mp4:
        import imageio_ffmpeg
        writer = imageio_ffmpeg.write_frames(str(args.output/"demo.mp4"), (1100, 740),
                                             fps=10, codec="libx264", pix_fmt_in="rgb24",
                                             pix_fmt_out="yuv420p", output_params=["-movflags","+faststart"])
        writer.send(None)
        for i, frame in enumerate(frames):
            for unused in range(28):
                writer.send(frame.tobytes())
            if i + 1 < len(frames):
                for t in range(1, 6):
                    writer.send(Image.blend(frame, frames[i+1], t/5).tobytes())
        writer.close()
    print(args.output)
