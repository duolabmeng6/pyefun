"""量化分类、OCR 结果和多轮对话的离线性质。服务调用使用进程内替身。"""

import sys
from base64 import b64encode
from collections import deque
from math import exp
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, call, patch

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.人工智能 import 通用文字识别 as OCR
from pyefun.人工智能.ChatGPT import 机器人连续聊天
from pyefun.人工智能.图像生成 import 图像生成


@st.composite
def 量化分数(draw):
    """同时覆盖有符号与无符号张量，含超出双精度连续整数范围的值。"""
    位数 = draw(st.sampled_from([8, 16, 32, 64]))
    有符号 = draw(st.booleans())
    下界 = -(2 ** (位数 - 1)) if 有符号 else 0
    上界 = 下界 + 2**位数 - 1
    取值 = st.integers(下界, 上界)
    return ("int" if 有符号 else "uint") + str(位数), draw(取值), draw(取值)


@given(数据=量化分数())
@example(数据=("uint8", 0, 1))
@example(数据=("int8", -128, 127))
@example(数据=("int64", 2**63 - 2, 2**63 - 1))
@example(数据=("uint64", 2**64 - 1, 2**64 - 2))
@settings(deadline=None)
def test_量化分数的概率比只取决于精确分差(数据):
    """两类中较小概率除以较大概率等于 exp(-分差)，整数减法不能回绕。"""
    np = pytest.importorskip("numpy")
    from pyefun.人工智能.ONNX分类模型推理 import softmax

    类型, 甲, 乙 = 数据
    分数 = np.array([[甲, 乙]], dtype=类型)
    with np.errstate(over="raise", invalid="raise", under="ignore"):
        概率 = softmax(分数)
    assert 概率.shape == (2,)
    assert np.all((0 <= 概率) & (概率 <= 1))
    assert 概率.sum() == pytest.approx(1)
    assert 概率.argmin() == int(甲 > 乙)
    assert min(概率) / max(概率) == pytest.approx(exp(-abs(甲 - 乙)), abs=1e-15)
    assert 分数.tolist() == [[甲, 乙]]


@given(
    数据=st.lists(st.integers(-100, 100), min_size=1, max_size=16),
    类型=st.sampled_from(["float16", "float32", "float64"]),
    偏移=st.integers(-500, 500),
)
@settings(deadline=None)
def test_浮点分数平移不改变概率或精度(数据, 类型, 偏移):
    np = pytest.importorskip("numpy")
    from pyefun.人工智能.ONNX分类模型推理 import softmax

    原始 = np.array(数据, dtype=类型)
    概率 = softmax(原始)
    assert 概率.dtype == 原始.dtype
    assert float(概率.sum()) == pytest.approx(1, abs=4 * float(np.finfo(类型).eps))
    np.testing.assert_array_equal(概率, softmax(原始 + np.asarray(偏移, dtype=类型)))


@given(内容=st.one_of(st.none(), st.lists(st.text(max_size=16), max_size=8)))
@example(内容=None)
def test_OCR空结果与逐段文本顺序一致(内容):
    """fb3d30f 修正 RapidOCR 的调用方式，c328ff8 增加无结果时的返回值。"""
    文字 = 内容 or []
    识别 = None if 内容 is None else [([(i, i)], 串, 0.75) for i, 串 in enumerate(文字)]
    替身 = Mock()
    替身.RapidOCR.return_value.return_value = (识别, None)
    with patch.dict(sys.modules, {"rapidocr_onnxruntime": 替身}):
        结果 = OCR.通用文字识别获取Json("模拟.png")
        assert OCR.通用文字识别获取文字("模拟.png") == " ".join(文字)
        assert 替身.mock_calls == [
            call.RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1),
            call.RapidOCR()("模拟.png"),
            call.RapidOCR()("模拟.png"),
        ]
    assert 结果[::2] == 文字
    assert 结果[1::2] == [
        {"text_box_position": [(i, i)], "text": 串, "confidence": "0.75"}
        for i, 串 in enumerate(文字)
    ]


@given(
    状态=st.sampled_from(["无数据", "空列表", "有首项"]),
    地址=st.sampled_from([None, "", "模拟图片地址"]),
    数据=st.none() | st.binary(max_size=48),
)
@example(状态="无数据", 地址=None, 数据=None)
@example(状态="空列表", 地址=None, 数据=b"")
@example(状态="有首项", 地址=None, 数据=None)
def test_图片服务按首项选择地址或内联数据且拒绝空响应(状态, 地址, 数据):
    """156d349 应拒绝缺少首项或缺少有效图片内容的结果。"""
    内联 = b64encode(数据).decode("ascii") if 数据 is not None else None
    服务 = MagicMock()
    客户端 = 服务.OpenAI.return_value.__enter__.return_value
    客户端.images.generate.return_value.data = {
        "无数据": None,
        "空列表": [],
        "有首项": [SimpleNamespace(url=地址, b64_json=内联)],
    }[状态]
    with patch.dict(sys.modules, {"openai": 服务}):
        if 状态 == "有首项" and (地址 or 数据):
            assert 图像生成("", "模拟") == (地址 or f"data:image/png;base64,{内联}")
        else:
            with pytest.raises(ValueError):
                图像生成("", "模拟")


@given(上限=st.integers(0, 6), 步骤=st.lists(st.booleans(), min_size=1, max_size=16))
@example(上限=0, 步骤=[True, False, True])
@example(上限=1, 步骤=[True, True, False])
def test_对话历史只保存最近成功的完整问答(上限, 步骤):
    """失败请求不挤掉已成功的问答，系统提示始终保留在首位。"""
    助手 = 机器人连续聊天("")
    助手.设定聊天内容("测试")
    助手.问答轮数 = 上限
    历史 = deque(maxlen=上限)
    with patch.object(助手, "_获取机器人回答") as 回复:
        for i, 成功 in enumerate(步骤):
            问题, 答案 = f"问{i}", f"答{i}"
            回复.side_effect = None if 成功 else TimeoutError
            回复.return_value = 答案
            if 成功:
                assert 助手.发送消息(问题) == 答案
                历史.append((问题, 答案))
            else:
                with pytest.raises(TimeoutError):
                    助手.发送消息(问题)
            assert 助手.问答列表[0] == {"role": "system", "content": "测试"}
            assert 助手.问答列表[1:] == [
                {"role": 角色, "content": 文本}
                for 问答 in 历史
                for 角色, 文本 in zip(("user", "assistant"), 问答, strict=True)
            ]


@given(st.lists(st.tuples(st.integers(0, 3), st.integers(0, 6)), min_size=1, max_size=24))
@example([(0, 0), (0, 1), (1, 0), (0, 1)])
@example([(0, i) for i in range(129)] + [(0, 0)])
@settings(max_examples=40, deadline=None)
def test_同企业会话按发送者独立保存并按创建顺序淘汰(步骤):
    """a396e8f 将会话键从企业换为发送者。只调用本地的自定义提示分支。"""
    from collections import OrderedDict

    from pyefun.人工智能 import aiserver as 服务

    会话 = OrderedDict()
    预期 = {}
    with (
        服务.app.app_context(),
        patch.dict(服务.os.environ, openai_api_key="local-test"),
        patch.object(服务, "全局机器人", 会话),
        patch.object(服务, "_读取消息") as 读取,
    ):
        for i, (企业, 人) in enumerate(步骤):
            发送者 = f"用户{人}"
            提示 = f"第{i}次设定"
            读取.return_value = (
                {"senderCorpId": f"企业{企业}", "senderId": 发送者},
                f"自定义,{提示}",
            )
            原对象 = 会话.get(发送者)
            assert 服务.aichat().status_code == 200
            if 原对象 is not None:
                assert 会话[发送者] is 原对象
            预期[发送者] = 提示
            if len(预期) > 128:
                del 预期[next(iter(预期))]
            assert list(会话) == list(预期)
            assert {键: 对象.聊天内容 for 键, 对象 in 会话.items()} == 预期
