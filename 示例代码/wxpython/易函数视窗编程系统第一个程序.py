"""点击按钮或用空格发出问候，关闭提示框后可继续输入。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="第一个窗口", size=(380, 200))
    面板 = 窗口.容器 = wx.容器(窗口)
    输入 = 窗口.编辑框1 = wx.编辑框(面板, value="易函数，你好", style=wx.TE_CENTRE)
    输入.文本颜色 = (174, 32, 32, 255)
    按钮 = 窗口.按钮1 = wx.按钮(面板, label="祖国，您好")

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        输入.内容 = "祖国，您好！"
        wx.信息框(输入.内容, "温馨提示", 父窗口=窗口)

    def 窗口1_创建完毕(event):
        print("窗口1_创建完毕")
        窗口.Unbind(wx.EVT_SHOW, handler=窗口1_创建完毕)
        event.Skip()

    窗口.Bind(wx.EVT_SHOW, 窗口1_创建完毕)
    按钮.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    布局 = wx.BoxSizer(wx.VERTICAL)
    for 控件 in (输入, 按钮):
        控件.SetFont(控件.GetFont().Larger())
        布局.Add(控件, 0, wx.ALL | wx.EXPAND, 16)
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
