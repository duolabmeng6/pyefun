"""配送方式只能选一种，是否附送清单可单独勾选。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="单选和复选", size=(375, 190))
    面板 = 窗口.容器 = wx.容器(窗口)
    窗口.单选框1 = wx.单选框(面板, label="快递配送", style=wx.RB_GROUP)
    窗口.单选框2 = wx.单选框(面板, label="到店自提")
    窗口.选择框1 = wx.选择框(面板, label="附送清单", style=wx.CHK_2STATE)
    窗口.按钮1 = wx.按钮(面板, label="选快递并附清单")

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        窗口.单选框1.选中 = True
        窗口.选择框1.选中 = True
        窗口.选择框1.标题居左 = True

    窗口.按钮1.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    选项 = wx.BoxSizer(wx.VERTICAL)
    for 控件 in (窗口.单选框1, 窗口.单选框2, 窗口.选择框1):
        选项.Add(控件, 0, wx.ALL, 8)
    布局 = wx.BoxSizer(wx.HORIZONTAL)
    布局.Add(选项, 1, wx.ALL, 10)
    布局.Add(窗口.按钮1, 0, wx.ALL, 16)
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
