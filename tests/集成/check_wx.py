"""在有 wxefun 和图形桌面的环境单独运行，事件只发给本进程控件。"""

import runpy
from pathlib import Path


def 检查() -> None:
    import wx

    示例 = (
        Path(__file__).resolve().parents[2] / "示例代码/wxefun/测试wx模块ui_易语言组件属性测试.py"
    )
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
    finally:
        窗口.Destroy()
        应用.Destroy()


if __name__ == "__main__":
    检查()
