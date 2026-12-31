"""从示例目录载入图片，改变窗口大小后图片保持居中。"""

from pathlib import Path


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="本地图片", size=(400, 280))
    面板 = 窗口.容器 = wx.容器(窗口)
    窗口.图片框1 = wx.图片框(面板, size=(320, 195))
    窗口.图片框1.图片 = str(Path(__file__).with_name("resources") / "bg.png")
    布局 = wx.BoxSizer(wx.VERTICAL)
    布局.AddStretchSpacer()
    布局.Add(窗口.图片框1, 0, wx.ALIGN_CENTER | wx.ALL, 12)
    布局.AddStretchSpacer()
    面板.SetSizer(布局)
    窗口.SetMinClientSize(布局.GetMinSize())
    窗口.Centre()
    return 窗口


def main() -> None:
    import wxefun as wx

    应用 = wx.App()
    窗口 = 创建窗口()
    窗口.Show()
    应用.MainLoop()


if __name__ == "__main__":
    main()
