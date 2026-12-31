"""用 Shift 或 Ctrl 多选，再试试按索引选中和修改项目。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="多选和修改列表项", size=(410, 250))
    面板 = 窗口.容器 = wx.容器(窗口)
    列表 = 窗口.列表框1 = wx.列表框(
        面板,
        size=(155, 160),
        choices=["a", "b", "c", "d", "apple", "e"],
        style=wx.列表框样式.扩展选择列表 | wx.列表框样式.自动排序,
    )
    按钮 = 窗口.按钮1 = wx.按钮(面板, label="选中两项并改名")
    按钮.置提示文本("选中第 2、3 项，修改第 3 项文字")

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        列表.选择项目(1)
        列表.选择项目(2)
        print("第 3 项原来的文字", 列表.取项目文本(2))
        列表.置项目文本(2, "测试一下")
        print(按钮.取提示文本())
        按钮.删除提示文本()
        按钮.提示文本 = "已修改第 3 项，可继续多选"

    按钮.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    布局 = wx.BoxSizer(wx.HORIZONTAL)
    布局.Add(列表, 1, wx.EXPAND | wx.ALL, 16)
    布局.Add(按钮, 0, wx.ALL, 16)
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
