"""综合控件示例。按组使用 wx 布局器，让控件适应字体和窗口大小。"""


def 创建窗口():
    import wxefun as wx
    from wx.adv import CAL_MONDAY_FIRST, DP_DROPDOWN
    from wx.propgrid import StringProperty

    窗口 = wx.窗口(None, title="易函数视窗编程系统", name="frame")
    面板 = 窗口.容器 = wx.容器(窗口)
    布局 = wx.BoxSizer(wx.HORIZONTAL)

    def 新列(标题):
        栏 = wx.BoxSizer(wx.VERTICAL)
        布局.Add(栏, 1, wx.EXPAND | wx.ALL, 12)

        def 放入(控件, 比例=0):
            栏.Add(控件, 比例, wx.EXPAND | wx.BOTTOM, 8)
            return 控件

        栏名 = 放入(wx.标签(面板, label=标题))
        栏名.SetFont(栏名.GetFont().Bold())
        return 放入

    输入 = 新列("输入与选择")
    选项 = ["示例1", "示例2"]
    窗口.编辑框1 = 输入(wx.编辑框(面板, value="", style=wx.TE_LEFT))
    窗口.编辑框1.SetHint("在这里输入文字")
    窗口.按钮2 = 输入(wx.按钮(面板, label="显示输入内容"))
    # 固定最小宽度，长内容按实际列宽省略，避免缩放时挤掉其他列。
    窗口.标签2 = 输入(
        wx.标签(面板, label="标签", size=(96, -1), style=wx.ST_ELLIPSIZE_END | wx.ST_NO_AUTORESIZE)
    )
    窗口.单选框1 = 输入(wx.单选框(面板, label="单选框"))
    窗口.选择框1 = 输入(wx.选择框(面板, label="选择框"))
    窗口.组合框1 = 输入(wx.组合框(面板, choices=选项, style=wx.组合框样式.可编辑列表式))
    窗口.列表框1 = 输入(wx.列表框(面板, choices=选项, size=(-1, 72)), 1)
    窗口.选择列表框1 = 输入(wx.选择列表框(面板, choices=选项, size=(-1, 72)), 1)
    窗口.分组单选框1 = 输入(wx.分组单选框(面板, label="单选项", choices=选项))
    窗口.整数微调框1 = 输入(wx.整数微调框(面板, min=0, max=100, initial=0))

    时间 = 新列("日期与进度")
    窗口.日期框1 = 时间(wx.日期框(面板, style=DP_DROPDOWN))
    窗口.日历框1 = 时间(wx.日历框(面板, style=CAL_MONDAY_FIRST))
    窗口.时间框1 = 时间(wx.时间框(面板))
    窗口.颜色选择器1 = 时间(wx.颜色选择器(面板, colour=wx.BLACK))
    时间(wx.标签(面板, label="拖动滑块调整进度"))
    窗口.进度条1 = 时间(wx.进度条(面板, range=100))
    窗口.进度条1.位置 = 40
    窗口.滑块条2 = 时间(wx.滑块条(面板, minValue=1, maxValue=100, value=40))
    窗口.滑块条2.Bind(wx.EVT_SLIDER, lambda 事件: 窗口.进度条1.SetValue(事件.GetInt()))
    窗口.横向滚动条1 = 时间(wx.滚动条(面板, style=wx.SB_HORIZONTAL))
    预览 = 时间(wx.BoxSizer(wx.HORIZONTAL), 1)
    窗口.图片框1 = wx.图片框(面板, bitmap=wx.ArtProvider.GetBitmap(wx.ART_INFORMATION))
    窗口.纵向滚动条1 = wx.滚动条(面板, style=wx.SB_VERTICAL)
    预览.Add(窗口.图片框1, 1, wx.ALIGN_CENTER_VERTICAL)
    预览.Add(窗口.纵向滚动条1, 0, wx.EXPAND)

    展示 = 新列("列表与展示")
    窗口.排序列表框1 = 展示(wx.排序列表框(面板, label="编辑", size=(254, 126)))
    窗口.排序列表框1.SetStrings(选项)
    窗口.超级列表框1 = 展示(wx.超级列表框(面板, size=(-1, 68), style=wx.LC_ICON))
    窗口.超级列表框1.InsertItem(0, "示例")
    窗口.属性表格1 = 展示(wx.属性表格(面板, size=(-1, 72)))
    窗口.属性表格1.Append(StringProperty("名称", value="示例"))
    图标 = wx.ArtProvider.GetBitmap(wx.ART_FOLDER_OPEN, wx.ART_BUTTON)
    窗口.图形按钮1 = 展示(wx.图形按钮(面板, bitmap=图标, label="图形按钮"))
    窗口.动画框1 = 展示(wx.动画框(面板, size=(-1, 32)))
    窗口.动画框1.SetInactiveBitmap(wx.ArtProvider.GetBitmap(wx.ART_GO_FORWARD, wx.ART_BUTTON))
    窗口.引导按钮1 = 展示(wx.引导按钮(面板, mainLabel="标签内容", note="描述内容"))
    窗口.浏览器1 = wx.浏览器(面板, size=(-1, 76), url="about:blank")
    网页 = 展示(窗口.浏览器1.浏览器对象, 1)
    网页.SetBackgroundColour(wx.WHITE)
    网页.SetPage('<meta charset="utf-8"><title>本地网页</title><p>本地网页</p>', "about:blank")

    def 显示输入(事件):
        窗口.标签2.SetLabelText(窗口.编辑框1.内容)
        print("按钮1_被单击")

    窗口.按钮2.绑定事件(wx.EVT_BUTTON, 显示输入)
    面板.Bind(wx.EVT_LEFT_DOWN, lambda 事件: print("窗口1_鼠标左键被按下"))
    面板.SetSizer(布局)
    外框 = wx.BoxSizer(wx.VERTICAL)
    外框.Add(面板, 1, wx.EXPAND)
    窗口.SetSizerAndFit(外框)
    窗口.Centre()
    return 窗口


def main() -> None:
    import wxefun as wx

    应用 = wx.App()
    窗口 = 创建窗口()
    窗口.Show()
    print("窗口1_创建完毕")
    应用.MainLoop()


if __name__ == "__main__":
    main()
