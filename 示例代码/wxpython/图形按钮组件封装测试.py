"""试用图形按钮的正常、聚焦、按下和禁用图片。"""

from pathlib import Path


def 创建窗口():
    import wxefun as wx

    窗口 = wx.窗口(None, title="图形按钮和链接", size=(420, 290))
    面板 = 窗口.容器 = wx.容器(窗口)
    输入 = 窗口.编辑框1 = wx.编辑框(面板, value="")
    输入.SetHint("在这里输入，或点击下方图形按钮")
    图标 = 窗口.图形按钮1 = wx.图形按钮(面板, size=(220, 62), bitmap=None, label="填入示例文字")
    目录 = Path(__file__).with_name("resources")
    图标.显示方式 = "缩放图片"
    图标.图片缩放大小 = (32, 32)
    图标.正常图片 = str(目录 / "hh1.png")
    图标.焦点图片 = str(目录 / "hh2.png")
    图标.按下图片 = str(目录 / "hh3.png")
    图标.禁止图片 = str(目录 / "hh4.png")
    按钮 = 窗口.按钮1 = wx.按钮(面板, label="禁用图形按钮")
    链接 = 窗口.超级链接框1 = wx.超级链接框(面板, label="清空文字", url="about:blank")

    def 图形按钮1_被单击(event):
        print("图形按钮1_被单击")
        输入.内容 = "青梅书店"

    def 按钮1_被单击(event):
        print("按钮1_被单击")
        图标.Enable(not 图标.IsEnabled())
        按钮.标题 = "禁用图形按钮" if 图标.IsEnabled() else "启用图形按钮"

    def 清空文字(event):
        输入.Clear()
        输入.SetFocus()

    图标.绑定事件(wx.事件.按钮被单击, 图形按钮1_被单击)
    按钮.绑定事件(wx.事件.按钮被单击, 按钮1_被单击)
    链接.绑定事件(wx.事件.链接被单击, 清空文字)
    布局 = wx.BoxSizer(wx.VERTICAL)
    for 控件 in (输入, 图标, 按钮, 链接):
        布局.Add(控件, 0, wx.EXPAND | wx.ALL, 10)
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
