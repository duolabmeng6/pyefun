"""历史 wxefun 示例，演示测试wx模块ui_易语言组件属性测试。运行条件见示例目录的 README。"""


def 创建窗口():
    """在现有 wx 应用中创建组件演示窗口。"""
    from pathlib import Path

    import wxefun as wx

    目录 = Path(__file__).resolve().parent

    class Frame(wx.Frame):
        def __init__(self):
            wx.Frame.__init__(
                self, None, title="测试组件属性", size=(529, 390), name="frame", style=541072384
            )
            self.启动窗口 = wx.容器(self)
            self.Centre()
            self.Bind(wx.EVT_MOTION, self.启动窗口_鼠标移动)

            self.按钮_测试 = wx.Button(
                self.启动窗口, size=(100, 48), pos=(128, 31), label="测试", name="button"
            )
            self.按钮_测试.绑定事件(wx.事件.按钮被点击, self.按钮_测试_按钮被单击)

            self.按钮_测试.鼠标指针 = wx.鼠标指针.手型

            self.编辑框1 = wx.编辑框(
                self.启动窗口, size=(100, 48), pos=(23, 30), value="", name="text", style=0
            )
            self.编辑框1.边框 = wx.边框.无边框

            self.下一张图片 = wx.Image(str(目录 / "1.jpg")).Scale(200, 200).ConvertToBitmap()
            self.图片框1 = wx.图片框(
                self.启动窗口,
                bitmap=self.下一张图片,
                size=(200, 200),
                pos=(19, 87),
                name="staticBitmap",
                style=0,
            )

            self.图片框1.图片 = wx.图片操作(str(目录 / "2.png")).设置宽度高度(200, 200).取位图()

            self.进度条1 = wx.进度条(
                self.启动窗口, range=100, size=(259, 37), pos=(243, 88), name="gauge", style=4
            )
            self.进度条1.位置 = 1

            self.列表框1 = wx.列表框(
                self.启动窗口, size=(257, 162), pos=(243, 133), name="listBox", choices=[], style=32
            )
            self.列表框1.Bind(wx.EVT_LISTBOX, self.列表框1_表项被单击)
            self.按钮_测试进度条 = wx.Button(
                self.启动窗口,
                size=(100, 48),
                pos=(244, 31),
                label="测试进度条",
                name="button",
                style=wx.按钮样式.文字在顶部,
            )
            self.按钮_测试进度条.Bind(wx.EVT_BUTTON, self.按钮_测试进度条_按钮被单击)
            self.按钮_测试列表框 = wx.Button(
                self.启动窗口, size=(100, 48), pos=(241, 297), label="测试_列表框", name="button"
            )
            self.按钮_测试列表框.Bind(wx.EVT_BUTTON, self.按钮_测试列表框_按钮被单击)
            self.按钮_测试图片加载 = wx.Button(
                self.启动窗口, size=(100, 48), pos=(23, 299), label="测试图片加载", name="button"
            )
            self.按钮_测试图片加载.Bind(wx.EVT_BUTTON, self.按钮_测试图片加载_按钮被单击)

            self.标签1 = wx.标签(
                self.启动窗口,
                size=(111, 46),
                pos=(360, 30),
                label="标签",
                name="staticText",
                style=wx.ALIGN_RIGHT,
            )
            self.标签2 = wx.标签(
                self.启动窗口,
                size=(111, 46),
                pos=(360, 60),
                label="标签标签标签标签标签标签标签标签标签标签",
                name="staticText",
                style=wx.标签样式.省略号在开头,
            )

            # 窗口自己的时钟在主线程更新控件，重复点击时重新计时。
            self.进度时钟 = wx.时钟(self)
            self.清空时钟 = wx.时钟(self)
            self.Bind(wx.EVT_TIMER, self.更新进度, self.进度时钟)
            self.Bind(wx.EVT_TIMER, lambda _: self.列表框1.Clear(), self.清空时钟)

        def 启动窗口_鼠标移动(self, event):
            print("启动窗口,鼠标移动")
            print(event.x, event.y)

        def 按钮_测试_按钮被单击(self, event):
            print("按钮_测试,按钮被单击")

        def 列表框1_表项被单击(self, event):
            print("列表框1,表项被单击")

        def 按钮_测试进度条_按钮被单击(self, event):
            print("按钮_测试进度条,按钮被单击")
            self.进度条1.位置 = 0
            self.进度时钟.启动(100)

        def 更新进度(self, event):
            self.进度条1.位置 += 1
            if self.进度条1.位置 >= self.进度条1.最大位置:
                self.进度时钟.停止()

        def 按钮_测试列表框_按钮被单击(self, event):
            print("按钮_测试列表框,按钮被单击")
            self.列表框1.列表项目 = [str(i) for i in range(100)]
            self.清空时钟.启动(2000, oneShot=True)

        def 按钮_测试图片加载_按钮被单击(self, event):
            print("按钮_测试图片加载,按钮被单击")
            当前图片 = self.图片框1.GetBitmap()
            self.图片框1.图片 = self.下一张图片
            self.下一张图片 = 当前图片

    return Frame()


def main() -> None:
    import wxefun as wx

    应用 = wx.App()
    窗口 = 创建窗口()
    窗口.Show()
    应用.MainLoop()


if __name__ == "__main__":
    main()
