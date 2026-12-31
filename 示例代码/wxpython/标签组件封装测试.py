"""缩小窗口时保留长标题末尾，点击按钮后读取新标题。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="读取和修改标题", size=(360, 180))
    面板 = 窗口.容器 = wx.容器(窗口)
    标签 = 窗口.标签1 = wx.标签(
        面板,
        label="青梅书店 / 配送记录 / 十二月 / 当日出库 / 第 0001 号订单",
        style=wx.ALIGN_RIGHT | wx.ST_NO_AUTORESIZE | wx.ST_ELLIPSIZE_START,
    )
    标签.SetMinSize((200, -1))
    窗口.按钮1 = wx.按钮(面板, label="修改标题")

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        标签.标题 = "测试标题属性的设置"
        print("测试获取标题属性", 标签.标题)

    窗口.按钮1.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    布局 = wx.BoxSizer(wx.VERTICAL)
    布局.Add(标签, 0, wx.ALL | wx.EXPAND, 20)
    布局.Add(窗口.按钮1, 0, wx.ALL | wx.ALIGN_RIGHT, 20)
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
