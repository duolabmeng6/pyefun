"""历史 wxefun 示例，演示图片框组件封装测试。运行条件见示例目录的 README。"""


def main() -> None:
    """仅在显式运行时加载单独维护的 wxefun 和启动桌面程序。"""
    from pathlib import Path

    import wxefun as wx

    目录 = Path(__file__).resolve().parent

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

            self.图片框1 = wx.图片框(self.容器, size=(204, 121), pos=(48, 37), style=0)
            self.图片框1.图片 = str(目录 / "resources" / "bg.png")

    class 应用(wx.App):
        def OnInit(self):
            self.窗口1 = 窗口1()
            self.窗口1.Show(True)
            return True

    app = 应用()
    app.MainLoop()


if __name__ == "__main__":
    main()
