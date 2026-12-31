"""在本机显示内嵌网页，点击按钮练习修改浏览器的位置。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="移动内嵌网页", size=(690, 480))
    面板 = 窗口.容器 = wx.容器(窗口)
    画布 = wx.容器(面板, size=(460, 420))
    网页 = 窗口.浏览器 = wx.浏览器(画布, size=(360, 320), pos=(0, 0), url="about:blank")
    网页.浏览器对象.SetPage(
        """<meta charset="utf-8"><style>body{padding:18px;color:#23405c}</style>
        <h2>内嵌网页</h2><p>这段文字来自本地示例。</p>
        <p>点击右侧按钮，网页会向右、向下各移动 100 像素。</p>""",
        "about:blank",
    )
    窗口.按钮1 = wx.按钮(面板, label="移动到 (100, 100)")

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        网页.左边 = 100
        网页.顶边 = 100

    窗口.按钮1.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    布局 = wx.BoxSizer(wx.HORIZONTAL)
    布局.Add(画布, 1, wx.EXPAND | wx.ALL, 12)
    布局.Add(窗口.按钮1, 0, wx.ALL, 12)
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
