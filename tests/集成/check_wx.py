"""在有 wxefun 和图形桌面的环境单独运行，事件只发给本进程控件。"""

import runpy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path


def 检查() -> None:
    import wx

    目录 = Path(__file__).resolve().parents[2] / "示例代码"
    示例 = 目录 / "wxefun/测试wx模块ui_易语言组件属性测试.py"
    应用 = wx.App()
    窗口 = runpy.run_path(str(示例))["创建窗口"]()

    def 点击(按钮):
        事件 = wx.CommandEvent(wx.EVT_BUTTON.typeId, 按钮.GetId())
        assert 按钮.ProcessWindowEvent(事件)

    try:
        点击(窗口.按钮_测试列表框)
        assert 窗口.列表框1.GetStrings() == [str(i) for i in range(100)]
        assert 窗口.清空时钟.IsOneShot() and 窗口.清空时钟.GetInterval() == 2000
        窗口.清空时钟.Notify()
        assert 窗口.列表框1.GetCount() == 0

        点击(窗口.按钮_测试进度条)
        for _ in range(100):
            assert 窗口.进度时钟.IsRunning()
            窗口.进度时钟.Notify()
        assert 窗口.进度条1.位置 == 100 and not 窗口.进度时钟.IsRunning()

        原图 = 窗口.图片框1.图片.ConvertToImage().GetData()
        点击(窗口.按钮_测试图片加载)
        assert 窗口.图片框1.图片.ConvertToImage().GetData() != 原图
        点击(窗口.按钮_测试图片加载)
        assert 窗口.图片框1.图片.ConvertToImage().GetData() == 原图

        综合 = runpy.run_path(str(目录 / "wxpython/12.py"))["创建窗口"]()
        try:
            内容 = "青梅书店 & 订单 001 " * 30
            综合.编辑框1.内容 = 内容
            点击(综合.按钮2)
            assert 综合.标签2.GetLabelText() == 内容
            for 增量 in (180, 0):
                宽, 高 = 综合.GetMinSize()
                综合.SetSize(宽 + 增量, 高 + 增量)
                综合.Layout()
                综合.容器.Layout()
                范围 = 综合.容器.GetClientRect()
                控件 = list(综合.容器.GetChildren())
                for 序号, 项 in enumerate(控件):
                    矩形 = 项.GetRect()
                    assert 矩形.width > 0 and 矩形.height > 0 and 范围.Contains(矩形)
                    assert not any(矩形.Intersects(其他.GetRect()) for 其他 in 控件[序号 + 1 :])
        finally:
            综合.Destroy()

        示例 = runpy.run_path(str(目录 / "wxpython/超级列表框封装测试.py"))["创建窗口"]()
        try:
            输出 = StringIO()
            with redirect_stdout(输出):
                点击(示例.按钮1)
                表 = 示例.超级列表框1
                assert 表.取表项数() == 101 and 表.取标题(100, 4) == "第4列100"
                表.CheckItem(100)
                点击(示例.按钮12)
                assert "第4列100" in 输出.getvalue()
                表.选择(1)
                表.选择(3)
                点击(示例.按钮2)
                assert 表.取表项数() == 99 and 表.取标题(1, 0) == "第0列2"
                assert 表.取标题(2, 0) == "第0列4"
                for 按钮, 行数 in (
                    (示例.按钮3, 10),
                    (示例.按钮6, 100),
                    (示例.按钮7, 29),
                    (示例.按钮8, 29),
                    (示例.按钮9, 29),
                    (示例.按钮14, 29),
                    (示例.按钮10, 100),
                ):
                    点击(按钮)
                    表 = 示例.超级列表框1
                    assert 表.取表项数() == 行数
                    if 行数 == 29:
                        assert 示例.图片组.GetImageCount() == 行数
                        assert 表.取标题(28, 0) == "选择夹"
                    点击(示例.按钮13)
                    assert 表.取现行选中项() == min(50, 行数 - 1)
                    if 行数 == 29:
                        assert "选择夹" in 示例.GetStatusBar().GetStatusText()
                    点击(示例.按钮11)
                    点击(示例.按钮4)
                    点击(示例.按钮5)
                    点击(示例.按钮13)
                    assert 表.取表项数() == 0
                    点击(示例.按钮1)
                    assert 表.取表项数() == 1 and 表.取标题(0, 0)
        finally:
            示例.Destroy()
    finally:
        窗口.Destroy()
        应用.Destroy()


if __name__ == "__main__":
    检查()
