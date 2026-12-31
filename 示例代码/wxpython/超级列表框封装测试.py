"""超级列表框的报表、勾选、图标和增删示例。运行条件见示例目录的 README。"""


def 创建窗口():
    """在已有的 wx 应用中创建示例窗口。"""
    from pathlib import Path

    import wxefun as wx

    样式 = wx.超级列表框样式
    图标目录 = Path(__file__).resolve().with_name("resources")
    组件名称 = (
        "指针 按钮 编辑框 标签 单选框 选择框 图片框 组合框 列表框 选择列表框 横向滚动条 "
        "纵向滚动条 进度条 滑块条 日期框 日历框 时间框 颜色选择器 图形按钮 动画框 排序列表框 "
        "引导按钮 超级列表框 分组单选框 超级链接框 整数微调框 小数微调框 属性表格 选择夹"
    ).split()

    def 编号图标(编号, 大小):
        图标 = wx.Bitmap(大小, 大小)
        画布 = wx.MemoryDC(图标)
        画布.SetBackground(wx.Brush("#E1EFFA"))
        画布.Clear()
        画布.SetTextForeground("#174F7A")
        画布.SetFont(wx.Font(wx.FontInfo(wx.Size(0, 大小 // 2)).Bold()))
        画布.DrawLabel(f"{编号:02d}", wx.Rect(0, 0, 大小, 大小), wx.ALIGN_CENTER)
        画布.SelectObject(wx.NullBitmap)
        return 图标

    class 窗口1(wx.窗口):
        def __init__(self):
            super().__init__(None, title="易函数视窗编程系统", name="frame", size=(860, 540))
            self.窗口1 = self
            self.容器 = wx.容器(self)
            self.CreateStatusBar().SetMinHeight(self.GetCharHeight() + 12)
            self.绑定事件(wx.EVT_SHOW, self.窗口1_创建完毕)
            self.列表区 = wx.BoxSizer(wx.VERTICAL)
            操作栏 = wx.BoxSizer(wx.HORIZONTAL)
            模式栏 = wx.BoxSizer(wx.VERTICAL)
            模式栏.Add(wx.标签(self.容器, label="显示方式"), 0, wx.ALL, 6)

            def 按钮(布局, 标题, 处理):
                控件 = wx.按钮(self.容器, label=标题)
                控件.绑定事件(wx.EVT_BUTTON, 处理)
                布局.Add(控件, 1 if 布局 is 操作栏 else 0, wx.EXPAND | wx.ALL, 3)
                return 控件

            self.按钮6 = 按钮(模式栏, "报表模式用法", self.按钮6_被单击)
            self.按钮10 = 按钮(模式栏, "带有选择框的列表", self.按钮10_被单击)
            self.按钮3 = 按钮(模式栏, "设置行高", self.按钮3_被单击)
            self.按钮7 = 按钮(模式栏, "大图标列表框用法", self.按钮7_被单击)
            self.按钮8 = 按钮(模式栏, "小图标列表框用法", self.按钮8_被单击)
            self.按钮9 = 按钮(模式栏, "普通列表框用法", self.按钮9_被单击)
            self.按钮14 = 按钮(模式栏, "单列带图标", self.按钮14_被单击)
            模式栏.Add(wx.标签(self.容器, label="输出到终端"), 0, wx.ALL, 6)
            self.按钮11 = 按钮(模式栏, "取现行选中项", self.按钮11_被单击)
            self.按钮12 = 按钮(模式栏, "取勾选的项目", self.按钮12_被单击)
            self.按钮4 = 按钮(模式栏, "遍历", self.按钮4_被单击)
            self.按钮1 = 按钮(操作栏, "增加", self.按钮1_被单击)
            self.按钮2 = 按钮(操作栏, "删除选中行", self.按钮2_被单击)
            self.按钮13 = 按钮(操作栏, "选择项目", self.按钮13_被单击)
            self.按钮5 = 按钮(操作栏, "清空", self.按钮5_被单击)

            主区 = wx.BoxSizer(wx.VERTICAL)
            主区.Add(self.列表区, 1, wx.EXPAND | wx.ALL, 3)
            主区.Add(操作栏, 0, wx.EXPAND)
            布局 = wx.BoxSizer(wx.HORIZONTAL)
            布局.Add(主区, 1, wx.EXPAND | wx.ALL, 8)
            布局.Add(模式栏, 0, wx.EXPAND | wx.ALL, 8)
            self.容器.SetSizer(布局)
            self.显示报表(勾选=True)
            self.SetMinClientSize(布局.GetMinSize())
            self.Centre()

        def 切换列表(self, 模式, 勾选=False):
            self.列表区.Clear(delete_windows=True)
            列表 = self.超级列表框1 = wx.超级列表框(
                self.容器, style=模式 | (0 if 勾选 else 样式.单一选择)
            )
            列表.绑定事件(wx.事件.当前表项被改变, self.超级列表框1_当前表项被改变)
            self.列表区.Add(列表, 1, wx.EXPAND)
            self.容器.Layout()
            self.按钮12.Disable()
            self.下一编号 = 0
            return 列表

        def 追加项目(self, 标题=None, 图标=-1):
            列表 = self.超级列表框1
            编号 = self.下一编号
            self.下一编号 += 1
            行 = 列表.插入表项(列表.取表项数(), 标题 or f"第0列{编号}", 图标)
            if self.列数 > 1:
                for 列 in range(1, self.列数):
                    列表.置标题(行, 列, f"第{列}列{编号}")
                if 行 % 2 == 0:
                    列表.设置项目背景颜色(行, (240, 240, 240))
                    列表.设置项目文本颜色(行, (0, 0, 255))
            return 行

        def 显示报表(self, 行数=100, 勾选=False, 行高=0):
            列表 = self.切换列表(样式.报表列表框, 勾选)
            if 勾选:
                self.按钮12.Enable(列表.启用选择框(True))
            if 行高:
                # GTK 需要实际的图片才能按图片高度排版。用透明占位图撑开行距。
                图片组 = wx.图片组类(1, 行高)
                图片组.加入(wx.Bitmap.FromRGBA(1, 行高, 0, 0, 0, 0))
                列表.置图片组(图片组, wx.IMAGE_LIST_SMALL)
            self.列数 = 5
            for 列 in range(self.列数):
                列表.插入列(列, f"第{列}列")
                列表.置列宽(列, 124 if 列 == 0 else 102)
            for _ in range(行数):
                self.追加项目()
            self.SetStatusText(f"报表共 {行数} 行，可选择行后操作。切换显示方式会重新加载示例。")

        def 显示组件图标(self, 模式, 大小):
            列表 = self.切换列表(模式)
            self.列数 = 1
            if 列表.InReportView():
                列表.插入列(0, "基本组件")
                列表.置列宽(0, 200)
            self.图片组 = wx.图片组类(大小, 大小, True)
            类型 = wx.IMAGE_LIST_NORMAL if 模式 == 样式.大图标列表框 else wx.IMAGE_LIST_SMALL
            for 编号, 名称 in enumerate(组件名称, 1):
                文件 = 图标目录 / f"{名称}.png"
                if 文件.is_file():
                    self.图片组.加入图片(str(文件), 大小, 大小)
                else:
                    self.图片组.加入(编号图标(编号, 大小))
            列表.置图片组(self.图片组, 类型)
            for 索引, 名称 in enumerate(组件名称):
                self.追加项目(名称, 索引)
            self.SetStatusText(f"基本组件共 {列表.取表项数()} 项。切换显示方式会重新加载示例。")

        def 窗口1_创建完毕(self, event):
            if event.IsShown():
                print("窗口1_创建完毕")
            event.Skip()

        def 超级列表框1_当前表项被改变(self, event):
            print("超级列表框1_当前表项被改变")
            行 = event.GetIndex()
            self.SetStatusText(f"已选第 {行 + 1} 项  {self.超级列表框1.取标题(行, 0)}")

        def 按钮1_被单击(self, event):
            标题 = f"新增项目{self.下一编号 + 1}" if self.列数 == 1 else None
            行 = self.追加项目(标题)
            self.超级列表框1.保证显示(行)
            self.SetStatusText(f"已增加第 {行 + 1} 项")

        def 按钮2_被单击(self, event):
            列表 = self.超级列表框1
            选中 = 列表.取选中的项目索引()
            for 行 in reversed(选中):
                列表.删除指定行(行)
            self.SetStatusText(f"已删除 {len(选中)} 项" if 选中 else "请先选中要删除的行")

        def 按钮5_被单击(self, event):
            self.超级列表框1.删除所有行()
            self.下一编号 = 0
            self.SetStatusText("已清空，点击“增加”重新添加项目")

        def 按钮3_被单击(self, event):
            self.显示报表(10, 行高=100)

        def 按钮6_被单击(self, event):
            self.显示报表()

        def 按钮7_被单击(self, event):
            self.显示组件图标(样式.大图标列表框, 64)

        def 按钮8_被单击(self, event):
            self.显示组件图标(样式.小图标列表框, 24)

        def 按钮9_被单击(self, event):
            self.显示组件图标(样式.普通列表框, 24)

        def 按钮10_被单击(self, event):
            self.显示报表(勾选=True)

        def 按钮14_被单击(self, event):
            self.显示组件图标(样式.报表列表框 | 样式.图标左边对齐, 24)

        def 输出项目(self, 行号):
            for 行 in 行号:
                print(*(self.超级列表框1.取标题(行, 列) for 列 in range(self.列数)))
            self.SetStatusText(f"已向终端输出 {len(行号)} 项")

        def 按钮4_被单击(self, event):
            数量 = self.超级列表框1.取表项数()
            print("表项数", 数量)
            self.输出项目(range(数量))

        def 按钮11_被单击(self, event):
            选中 = self.超级列表框1.取选中的项目索引()
            print("选中项目数量", len(选中), "选中行索引", 选中)
            self.输出项目(选中)

        def 按钮12_被单击(self, event):
            勾选 = self.超级列表框1.选择框取选中项目索引()
            print("选择框取选中项目索引", 勾选)
            self.输出项目(勾选)

        def 按钮13_被单击(self, event):
            列表 = self.超级列表框1
            行数 = 列表.取表项数()
            if not 行数:
                self.SetStatusText("当前列表为空，请先增加项目")
                return
            行 = min(50, 行数 - 1)
            列表.选择(行)
            列表.保证显示(行)

    return 窗口1()


def main() -> None:
    """仅在显式运行时启动桌面程序。"""
    import wxefun as wx

    应用 = wx.App()
    窗口 = 创建窗口()
    窗口.Show()
    应用.MainLoop()


if __name__ == "__main__":
    main()
