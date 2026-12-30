"""通过布局器让超级列表始终填满窗口，运行条件见示例目录的 README。"""


def main() -> None:
    import wxefun as wx

    应用 = wx.App()
    窗口 = wx.Frame(None, title="超级列表", size=(400, 300))
    窗口.启动窗口 = wx.Panel(窗口)
    样式 = wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_VRULES | wx.LC_HRULES
    列表 = 窗口.超级列表框1 = wx.ListCtrl(窗口.启动窗口, style=样式)
    布局 = wx.BoxSizer(wx.VERTICAL)
    布局.Add(列表, 1, wx.EXPAND)
    窗口.启动窗口.SetSizer(布局)
    列表.插入列(0, "标题", 0, 100)
    列表.插入列(0, "一列", 0, 100)
    for i in range(10):
        行 = 列表.插入行(0, str(i))
        列表.置标题(行, 1, str(i))
    窗口.Centre()
    窗口.Show()
    应用.MainLoop()


if __name__ == "__main__":
    main()
