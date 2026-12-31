"""在本地模拟查询库存。每行一个产品编号，使用 UTF-8 文本文件。"""


def 创建窗口():
    from threading import Event

    import wxefun as wx

    import pyefun as efun

    def 模拟库存(停止):
        # 等待可以被打断，后台任务不持有窗口或操作控件。
        if not 停止.wait(efun.取随机数(1, 3)):
            return efun.取随机数(1, 9999)

    class 库存表(wx.超级列表框):
        编号 = ()

        def OnGetItemImage(self, 行):
            # wxefun 用图片列表设置行高，虚拟列表必须明确每行没有图标。
            return -1

        def OnGetItemText(self, 行, 列):
            """虚拟列表按需取值，导入时无需逐个创建原生表项。"""
            if 列 == 0:
                return str(行 + 1)
            if 列 == 1:
                return self.编号[行]
            return self.结果.get(行, ("", "", ""))[列 - 2]

        def 更新(self, 行, 状态, 数量=""):
            self.结果[行] = 数量, 状态, ""
            self.刷新项目(行)

    class 窗口1(wx.窗口):
        工作池 = None

        def __init__(self):
            super().__init__(None, title="库存监控软件", size=(960, 536), name="frame")
            self.窗口1 = self
            面板 = self.容器 = wx.容器(self)
            模式 = wx.LC_REPORT | wx.LC_VIRTUAL | wx.LC_HRULES | wx.LC_VRULES | wx.LC_SINGLE_SEL
            表 = self.超级列表框1 = 库存表(面板, style=模式)
            表.插入列(0, "序号", 2, 80)
            表.插入列(1, "监控id", 0, 260)
            表.插入列(2, "库存", 2, 100)
            表.插入列(3, "监控状态", 2, 160)
            表.插入列(4, "备注", 2, 200)
            表.行高 = 32

            self.按钮1 = wx.按钮(面板, label="导入产品信息")
            self.按钮2 = wx.按钮(面板, label="开始工作")
            self.标签1 = wx.标签(面板, label="请导入 UTF-8 文件，每行一个产品编号")
            self.标签2 = wx.标签(面板, label="工作线程")
            self.编辑框1 = wx.编辑框(面板, size=(80, -1), value="5", style=wx.TE_CENTRE)
            self.按钮1.绑定事件(wx.EVT_BUTTON, self.按钮1_被单击)
            self.按钮2.绑定事件(wx.EVT_BUTTON, self.按钮2_被单击)
            self.时钟 = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self.刷新进度, self.时钟)
            self.Bind(wx.EVT_CLOSE, self.关闭)
            self.Bind(wx.EVT_SHOW, self.窗口1_创建完毕)

            操作 = wx.BoxSizer(wx.HORIZONTAL)
            for 控件 in (self.按钮1, self.按钮2, self.标签1, self.标签2, self.编辑框1):
                操作.Add(控件, 1 if 控件 is self.标签1 else 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 6)
            布局 = wx.BoxSizer(wx.VERTICAL)
            布局.Add(表, 1, wx.EXPAND | wx.ALL, 8)
            布局.Add(操作, 0, wx.EXPAND | wx.ALL, 4)
            面板.SetSizer(布局)
            self.SetMinClientSize(布局.GetMinSize())
            self.Centre()

        def 窗口1_创建完毕(self, event):
            if event.IsShown():
                print("窗口1_创建完毕")
            event.Skip()

        def 按钮1_被单击(self, event):
            文件 = wx.通用对话框_打开文件(标题="请选择产品清单", 初始路径=efun.取运行目录())
            if 文件:
                self.导入数据到表格(文件)

        def 导入数据到表格(self, 文件路径):
            try:
                内容 = efun.读入文件(文件路径).decode("utf-8-sig")
            except (OSError, UnicodeError):
                self.标签1.标题 = "读取失败，请检查文件权限和 UTF-8 编码"
                return
            编号 = [行 for 行 in 内容.splitlines() if 行.strip()]
            if not 编号 or "\0" in 内容:
                self.标签1.标题 = "未读到有效产品编号，请检查文件"
                return

            表 = self.超级列表框1
            表.设置项目数量(0)
            表.编号 = 编号
            表.结果 = {}
            表.设置项目数量(len(编号))
            表.保证显示(0)
            self.标签1.标题 = f"已导入 {len(编号)} 项，点击开始工作模拟查询库存"

        def 按钮2_被单击(self, event):
            if self.工作池:
                self.工作结束(f"已停止，已完成 {self.完成数量} 项")
                return
            表 = self.超级列表框1
            if not 表.编号:
                self.标签1.标题 = "请先导入产品信息"
                return
            try:
                线程数 = efun.到整数(self.编辑框1.内容)
            except (ValueError, OverflowError):
                线程数 = 0
            if 线程数 < 1:
                self.标签1.标题 = "请输入大于 0 的工作线程数"
                return

            self.工作池 = efun.线程池(min(线程数, len(表.编号)), 投递任务时阻塞=False)
            self.停止 = Event()
            self.在查 = {}
            self.完成数量 = 0
            表.结果.clear()
            表.Refresh()
            self.按钮1.Disable()
            self.编辑框1.Disable()
            self.按钮2.标题 = "停止工作"
            self.时钟.Start(50)
            self.刷新进度()

        def 刷新进度(self, event=None):
            # 仅主线程刷新控件。并发不超过设定值，也不提前排队整份清单。
            if not self.工作池:
                return
            表 = self.超级列表框1
            数量 = len(表.编号)
            就绪 = [行 for 行, 任务 in self.在查.items() if 任务.done()]
            for 行 in 就绪:
                任务 = self.在查.pop(行)
                if 任务.exception():
                    表.更新(行, "查询失败")
                else:
                    表.更新(行, "查询成功", str(任务.result()))
            if 就绪:
                表.选择(就绪[-1])
                表.保证显示(就绪[-1])
                self.完成数量 += len(就绪)
            完成 = self.完成数量
            if 就绪 or not self.在查:
                self.标签1.标题 = f"进度 {完成 / 数量:.2%} 共 {数量} 项，已完成 {完成} 项"
            if 完成 == 数量:
                self.工作结束()
                return
            # 每次最多启动 8 项。即使误填很大的线程数，仍能点击停止。
            下一行 = 完成 + len(self.在查)
            上限 = min(数量, 完成 + self.工作池.最大线程数量, 下一行 + 8)
            for 行 in range(下一行, 上限):
                try:
                    self.在查[行] = self.工作池.投递任务(模拟库存, self.停止)
                except RuntimeError:
                    self.工作结束("启动线程失败，请减少工作线程数后重试")
                    return
                表.更新(行, "查询中")

        def 工作结束(self, 提示=""):
            self.时钟.Stop()
            self.停止.set()
            self.工作池.shutdown(wait=False, cancel_futures=True)
            self.工作池 = None
            for 行 in self.在查:
                self.超级列表框1.更新(行, "已停止")
            self.在查.clear()
            if 提示:
                self.标签1.标题 = 提示
            self.按钮1.Enable()
            self.编辑框1.Enable()
            self.按钮2.标题 = "开始工作"

        def 关闭(self, event):
            if self.工作池:
                self.工作结束()
            event.Skip()

    return 窗口1()


def main() -> None:
    import wxefun as wx

    应用 = wx.App()
    窗口 = 创建窗口()
    窗口.Show()
    应用.MainLoop()


if __name__ == "__main__":
    main()
