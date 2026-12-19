"""历史 wxefun 示例，演示列表框组件封装测试。运行条件见示例目录的 README。"""


def main() -> None:
    """仅在显式运行时加载单独维护的 wxefun 和启动桌面程序。"""
    import wxefun as wx

    class 窗口1(wx.窗口):
        def __init__(self):
            self.初始化界面()

        def 初始化界面(self):
            wx.窗口.__init__(
                self,
                None,
                title="易函数视窗编程系统",
                size=(380, 250),
                name="frame",
                style=wx.窗口边框.普通可调边框 & ~(wx.MAXIMIZE_BOX),
            )
            self.容器 = wx.容器(self)
            self.Centre()
            self.窗口1 = self

            self.列表框1 = wx.列表框(
                self.容器,
                size=(159, 180),
                pos=(16, 8),
                name="listBox",
                choices=[],
                style=wx.列表框样式.扩展选择列表
                | wx.列表框样式.禁用垂直滚动条
                | wx.列表框样式.自动排序,
            )
            self.列表框1.置列表项目(["123", "3213", "312312", "12", "12", "12", ""])
            self.按钮1 = wx.按钮(self.容器, size=(114, 28), pos=(207, 14), label="按钮")
            self.按钮1.绑定事件(wx.事件.被单击, self.按钮1_被单击)
            self.列表框1.列表项目 = ["a", "b", "c", "d", "apple", "e"]
            self.按钮1.置提示文本("置提示文本置提示文本置提示文本置提示文本")

        def 按钮1_被单击(self, event):
            print("按钮1_被单击")
            self.列表框1.选择项目(1)
            self.列表框1.选择项目(2)
            print("self.列表框1.取项目文本(2)", self.列表框1.取项目文本(2))
            self.列表框1.置项目文本(2, "测试一下")

            print(self.按钮1.取提示文本())
            self.按钮1.删除提示文本()
            self.按钮1.置提示文本("置提示文本置提示文本置提示文本置提示文本")
            self.按钮1.置提示文本("")
            self.按钮1.提示文本 = "提示文本"

    class 应用(wx.App):
        def OnInit(self):
            self.窗口1 = 窗口1()
            self.窗口1.Show(True)
            return True

    app = 应用()
    app.MainLoop()


if __name__ == "__main__":
    main()
