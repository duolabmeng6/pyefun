"""在有 wxefun 和图形桌面的环境单独运行，事件只发给本进程控件。"""

import runpy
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
    finally:
        窗口.Destroy()
        应用.Destroy()


if __name__ == "__main__":
    检查()
