"""处理本机链接点击事件，显示访问状态，不启动外部浏览器。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="处理链接点击", size=(350, 180))
    面板 = 窗口.容器 = wx.容器(窗口)
    链接 = 窗口.超级链接框1 = wx.超级链接框(面板, label="查看示例链接", url="about:blank")
    链接.未访问颜色 = (27, 83, 156, 255)
    链接.焦点颜色 = (164, 47, 32, 255)
    窗口.标签1 = wx.标签(面板, label="尚未点击")

    def 窗口1_创建完毕(event):
        print("窗口1_创建完毕")
        窗口.Unbind(wx.EVT_SHOW, handler=窗口1_创建完毕)
        event.Skip()

    def 点击链接(event):
        链接.置访问状态()
        窗口.标签1.标题 = "已点击链接"
        面板.Layout()

    窗口.Bind(wx.EVT_SHOW, 窗口1_创建完毕)
    链接.绑定事件(wx.事件.链接被单击, 点击链接)
    布局 = wx.BoxSizer(wx.VERTICAL)
    布局.Add(链接, 0, wx.ALL | wx.ALIGN_CENTER, 18)
    布局.Add(窗口.标签1, 0, wx.ALL | wx.ALIGN_CENTER, 18)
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
