"""编辑、选择、清空和批量添加组合框选项。事件顺序可在终端查看。"""


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="编辑和选择列表项", size=(420, 250))
    面板 = 窗口.容器 = wx.容器(窗口)
    框 = 窗口.组合框1 = wx.组合框(
        面板,
        size=(190, -1),
        choices=["a", "b", "c", "d", "apple", "e"],
        style=wx.组合框样式.可编辑下拉式 | wx.组合框样式.自动排序,
    )
    框.现行选中项 = 0

    def 组合框1_列表项被选择(event):
        print("组合框1_列表项被选择", 框.现行选中项, 框.取选中项文本())

    def 组合框1_编辑内容被改变(event):
        print("组合框1_编辑内容被改变")

    def 组合框1_将弹出列表(event):
        print("组合框1_将弹出列表")

    def 组合框1_列表被关闭(event):
        # 关闭事件可能先于选择事件。按 Esc 或自由输入时，索引也可能是 -1。
        print("组合框1_列表被关闭")

    框.绑定事件(wx.事件.列表项被选择, 组合框1_列表项被选择)
    框.绑定事件(wx.事件.编辑内容被改变, 组合框1_编辑内容被改变)
    框.绑定事件(wx.事件.将弹出列表, 组合框1_将弹出列表)
    框.绑定事件(wx.事件.列表被关闭, 组合框1_列表被关闭)

    def 按钮1_被单击(event):
        print("按钮1_被单击", 框.内容)
        框.内容 = "示例文字"

    def 按钮2_被单击(event):
        print("按钮2_被单击")
        框.清空()
        if 框.内容:
            框.内容 = ""

    def 按钮3_被单击(event):
        print("按钮3_被单击")
        框.加入项目([str(i) for i in range(100)])

    def 按钮4_被单击(event):
        print("按钮4_被单击")
        for i in range(框.取项目数()):
            print(i, 框.取项目文本(i))

    操作 = wx.BoxSizer(wx.VERTICAL)

    def 按钮(标题, 事件):
        控件 = wx.按钮(面板, label=标题)
        控件.绑定事件(wx.事件.按钮被单击, 事件)
        操作.Add(控件, 0, wx.EXPAND | wx.BOTTOM, 8)
        return 控件

    窗口.按钮1 = 按钮("写入示例文字", 按钮1_被单击)
    窗口.按钮2 = 按钮("清空", 按钮2_被单击)
    窗口.按钮3 = 按钮("添加 100 项", 按钮3_被单击)
    窗口.按钮4 = 按钮("在终端列出全部", 按钮4_被单击)
    布局 = wx.BoxSizer(wx.HORIZONTAL)
    布局.Add(框, 1, wx.ALL, 16)
    布局.Add(操作, 0, wx.ALL, 16)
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
