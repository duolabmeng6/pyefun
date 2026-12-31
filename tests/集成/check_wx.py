"""在有 wxefun 和图形桌面的环境单独运行，事件只发给本进程控件。"""

import runpy
from concurrent.futures import Future
from contextlib import contextmanager, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


@contextmanager
def _组件(目录, 名称):
    路径 = 目录 / "wxpython" / f"{名称}.py"
    窗口 = runpy.run_path(str(路径))["创建窗口"]()
    try:
        yield 窗口
        for 增量 in (180, 0):
            宽, 高 = 窗口.GetMinSize()
            窗口.SetSize(宽 + 增量, 高 + 增量)
            窗口.Layout()
            窗口.容器.Layout()
            范围 = 窗口.容器.GetClientRect()
            控件 = list(窗口.容器.GetChildren())
            for 序号, 项 in enumerate(控件):
                矩形 = 项.GetRect()
                assert 矩形.width > 0 and 矩形.height > 0 and 范围.Contains(矩形), 名称
                assert not any(矩形.Intersects(其他.GetRect()) for 其他 in 控件[序号 + 1 :]), 名称
    finally:
        窗口.Destroy()


def _检查选择(目录, 点击):
    import wx

    with _组件(目录, "组合框组件封装测试") as 示例, redirect_stdout(StringIO()) as 输出:
        框 = 示例.组合框1
        框.内容 = "自填内容"
        for _ in range(2):
            事件 = wx.CommandEvent(wx.EVT_COMBOBOX_CLOSEUP.typeId, 框.GetId())
            assert 框.ProcessWindowEvent(事件)
            点击(示例.按钮2)
            assert not 框.GetStrings() and not 框.内容
        assert "发生异常" not in 输出.getvalue()
        点击(示例.按钮3)
        assert sorted(框.GetStrings()) == sorted(map(str, range(100)))
        点击(示例.按钮4)
        assert f"99 {框.取项目文本(99)}" in 输出.getvalue()
        点击(示例.按钮1)
        assert 框.内容
    with _组件(目录, "列表框组件封装测试") as 示例:
        for _ in range(2):
            点击(示例.按钮1)
            assert len(示例.列表框1.GetSelections()) == 2 and 示例.按钮1.GetToolTipText()
    with _组件(目录, "单选框和复选框组件封装测试") as 示例:
        示例.单选框2.选中 = True
        点击(示例.按钮1)
        assert 示例.单选框1.选中 and not 示例.单选框2.选中 and 示例.选择框1.选中


def _检查显示(目录, 点击):
    import wx
    import wxefun

    def 点击链接(链接):
        事件 = wx.adv.HyperlinkEvent(链接, 链接.GetId(), 链接.GetURL())
        assert 链接.ProcessWindowEvent(事件)

    with (
        _组件(目录, "易函数视窗编程系统第一个程序") as 示例,
        patch.object(wxefun, "信息框") as 消息,
    ):
        点击(示例.按钮1)
        assert 示例.编辑框1.内容 == "祖国，您好！"
        消息.assert_called_once()
    with _组件(目录, "标签组件封装测试") as 示例:
        点击(示例.按钮1)
        assert 示例.标签1.标题 == "测试标题属性的设置"
    with _组件(目录, "图片框组件封装测试") as 示例:
        assert 示例.图片框1.图片.IsOk()
    with _组件(目录, "图形按钮组件封装测试") as 示例:
        点击(示例.图形按钮1)
        assert 示例.编辑框1.内容
        for 可用 in (False, True):
            点击(示例.按钮1)
            assert 示例.图形按钮1.IsEnabled() == 可用
        点击链接(示例.超级链接框1)
        assert not 示例.编辑框1.内容
    with _组件(目录, "超级链接框组件封装测试") as 示例:
        点击链接(示例.超级链接框1)
        assert "已点击" in 示例.标签1.标题
    with _组件(目录, "浏览器组件封装测试") as 示例:
        点击(示例.按钮1)
        assert (示例.浏览器.左边, 示例.浏览器.顶边) == (100, 100)


def _检查库存(目录, 点击):
    from pyefun import 线程池

    with _组件(目录, "超级列表框用例2") as 示例:
        with TemporaryDirectory() as 临时:
            路径 = Path(临时) / "产品.txt"
            路径.write_bytes("0012\r\n\r\n书店 002\r\n".encode("utf-8-sig"))
            示例.导入数据到表格(路径)
            表 = 示例.超级列表框1
            for 内容 in (b"\xff", b"\r\n", b"A\x00B"):
                路径.write_bytes(内容)
                示例.导入数据到表格(路径)
                assert [表.取标题(i, 1) for i in range(表.取表项数())] == ["0012", "书店 002"]
        for 错误数量 in ("", "0", "-1", "五", "1e999"):
            示例.编辑框1.内容 = 错误数量
            点击(示例.按钮2)
            assert 示例.按钮1.IsEnabled() and "线程" in 示例.标签1.标题
        示例.编辑框1.内容 = "1"
        with patch.object(线程池, "投递任务", side_effect=RuntimeError("无法启动线程")):
            点击(示例.按钮2)
            assert 示例.按钮1.IsEnabled() and "线程" in 示例.标签1.标题
        for _ in range(2):
            点击(示例.按钮2)
            assert not 示例.按钮1.IsEnabled() and not 示例.编辑框1.IsEnabled()
            assert 表.取标题(0, 3) == "查询中" and not 表.取标题(1, 3)
            点击(示例.按钮2)
            assert 示例.按钮1.IsEnabled() and 示例.编辑框1.IsEnabled()
            assert "停止" in 示例.标签1.标题 and 表.取标题(0, 3) == "已停止"
        失败, 成功 = Future(), Future()
        失败.set_exception(ValueError("无库存信息"))
        成功.set_result(23)
        with patch.object(线程池, "投递任务", side_effect=[失败, 成功]):
            点击(示例.按钮2)
            示例.刷新进度()
            示例.刷新进度()
            assert 表.取标题(0, 3) == "查询失败" and 表.取标题(1, 2) == "23"
            assert 示例.按钮1.IsEnabled() and "100.00%" in 示例.标签1.标题


def 检查() -> None:
    import wx

    目录 = Path(__file__).resolve().parents[2] / "示例代码"
    示例 = 目录 / "wxefun/测试wx模块ui_易语言组件属性测试.py"
    应用 = wx.App()
    窗口 = runpy.run_path(str(示例))["创建窗口"]()

    def 点击(按钮):
        事件 = wx.CommandEvent(wx.EVT_BUTTON.typeId, 按钮.GetId())
        assert 按钮.ProcessWindowEvent(事件)

    try:
        点击(窗口.按钮_测试列表框)
        assert 窗口.列表框1.GetStrings() == [str(i) for i in range(100)]
        assert 窗口.清空时钟.IsOneShot() and 窗口.清空时钟.GetInterval() == 2000
        窗口.清空时钟.Notify()
        assert 窗口.列表框1.GetCount() == 0

        点击(窗口.按钮_测试进度条)
        for _ in range(100):
            assert 窗口.进度时钟.IsRunning()
            窗口.进度时钟.Notify()
        assert 窗口.进度条1.位置 == 100 and not 窗口.进度时钟.IsRunning()

        原图 = 窗口.图片框1.图片.ConvertToImage().GetData()
        点击(窗口.按钮_测试图片加载)
        assert 窗口.图片框1.图片.ConvertToImage().GetData() != 原图
        点击(窗口.按钮_测试图片加载)
        assert 窗口.图片框1.图片.ConvertToImage().GetData() == 原图

        with _组件(目录, "12") as 综合:
            内容 = "青梅书店 & 订单 001 " * 30
            综合.编辑框1.内容 = 内容
            点击(综合.按钮2)
            assert 综合.标签2.GetLabelText() == 内容
        with _组件(目录, "超级列表框封装测试") as 示例:
            输出 = StringIO()
            with redirect_stdout(输出):
                点击(示例.按钮1)
                表 = 示例.超级列表框1
                assert 表.取表项数() == 101 and 表.取标题(100, 4) == "第4列100"
                表.CheckItem(100)
                点击(示例.按钮12)
                assert "第4列100" in 输出.getvalue()
                表.选择(1)
                表.选择(3)
                点击(示例.按钮2)
                assert 表.取表项数() == 99 and 表.取标题(1, 0) == "第0列2"
                assert 表.取标题(2, 0) == "第0列4"
                for 按钮, 行数 in (
                    (示例.按钮3, 10),
                    (示例.按钮6, 100),
                    (示例.按钮7, 29),
                    (示例.按钮8, 29),
                    (示例.按钮9, 29),
                    (示例.按钮14, 29),
                    (示例.按钮10, 100),
                ):
                    点击(按钮)
                    表 = 示例.超级列表框1
                    assert 表.取表项数() == 行数
                    if 行数 == 29:
                        assert 示例.图片组.GetImageCount() == 行数
                        assert 表.取标题(28, 0) == "选择夹"
                    点击(示例.按钮13)
                    assert 表.取现行选中项() == min(50, 行数 - 1)
                    if 行数 == 29:
                        assert "选择夹" in 示例.GetStatusBar().GetStatusText()
                    点击(示例.按钮11)
                    点击(示例.按钮4)
                    点击(示例.按钮5)
                    点击(示例.按钮13)
                    assert 表.取表项数() == 0
                    点击(示例.按钮1)
                    assert 表.取表项数() == 1 and 表.取标题(0, 0)
        _检查库存(目录, 点击)
        _检查选择(目录, 点击)
        _检查显示(目录, 点击)
    finally:
        窗口.Destroy()
        应用.Destroy()


if __name__ == "__main__":
    检查()
