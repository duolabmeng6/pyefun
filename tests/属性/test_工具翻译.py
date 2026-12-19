"""离线生成不同语言、空结果和转义组合，验证从请求构造到响应解析的边界。"""

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, quote, urlsplit

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from pyefun.翻译 import DeepL, 搜狗免费, 阿里云免费
from pyefun.翻译 import 翻译工厂类 as 工厂

文本 = st.text(max_size=80)
语种 = st.sampled_from(("en", "zh", "de", "zh-CHS"))


@given(文本, 文本, 语种, 语种)
@example("测试 & = ?#\n 🍵", "示例", "en", "zh")
@settings(max_examples=40)
def test_各翻译入口用HTTPS传递完整内容且占位入口不发请求(原文, 译文, 源语言, 目标语言):
    """同一组输入按服务协议分别编码到 URL、JSON 和表单，输出均来自替身。"""
    网络 = Mock()
    网络.utils.quote = quote
    网络.get.return_value.text = json.dumps({"trans_result": [{"dst": 译文}]})
    网络.request.return_value.text = json.dumps({"target": [译文]})
    网络.post.return_value.json.return_value = {"content": {"out": 译文}}
    with (
        patch.object(工厂.百度, "requests", 网络),
        patch.object(工厂.彩云小译, "requests", 网络),
        patch.object(工厂.爱词霸免费, "requests", 网络),
        patch("requests.Session.request", side_effect=AssertionError("禁止实际请求")) as 真实会话,
    ):
        with pytest.raises(NotImplementedError):
            工厂.谷歌翻译类().翻译(原文, 源语言, 目标语言)
        assert not 网络.mock_calls
        for 入口 in (
            工厂.百度翻译类("id", "key"),
            工厂.彩云小译翻译类("令牌"),
            工厂.爱词霸翻译类(),
        ):
            assert 入口.翻译(原文, 源语言, 目标语言) == 译文
        真实会话.assert_not_called()

    assert [方法 for 方法, _, _ in 网络.method_calls] == ["get", "request", "post"]
    百度地址 = urlsplit(网络.get.call_args.args[0])
    方法, 彩云地址 = 网络.request.call_args.args
    爱词霸地址 = 网络.post.call_args.args[0]
    assert 方法 == "POST"
    assert {百度地址.scheme, urlsplit(彩云地址).scheme, urlsplit(爱词霸地址).scheme} == {"https"}
    查询 = parse_qs(百度地址.query, keep_blank_values=True)
    assert (查询["q"], 查询["from"], 查询["to"]) == ([原文], [源语言], [目标语言])
    正文 = json.loads(网络.request.call_args.kwargs["data"])
    assert 正文["source"] == [原文] and 正文["trans_type"] == f"{源语言}2{目标语言}"
    assert 网络.post.call_args.kwargs["data"] == {"q": 原文, "from": 源语言, "to": 目标语言}


@given(文本, 文本, st.booleans(), st.booleans())
@example("中英混排", '他说"你好"\n第二行', False, False)
@example("表情", "🍵", True, True)
def test_搜狗还原译文而非JSON转义字符(原文, 译文, 转义, 紧凑):
    """无论是否转义汉字、插入空白，页面中的 JSON 字段均提取出原始译文。"""
    配置 = {"content": [{"dit": 译文}], "other": 原文}
    数据 = json.dumps(配置, ensure_ascii=转义, separators=(",", ":") if 紧凑 else None)
    客户端 = Mock()
    客户端.get.return_value.text = f"<script>window.data = {数据};</script>"
    with patch.object(搜狗免费, "requests", 客户端):
        assert 搜狗免费.搜狗翻译(原文) == 译文
    assert 客户端.get.call_args.kwargs["params"]["keyword"] == 原文


@given(st.sampled_from(("", "null", "[]", "false", "{}", '""', '"未闭合', "123")))
def test_搜狗缺少文本型译文返回空串(字段):
    响应 = SimpleNamespace(text='{"dit":' + 字段 + "}")
    with patch.object(搜狗免费, "requests", SimpleNamespace(get=lambda *a, **kw: 响应)):
        assert 搜狗免费.搜狗翻译("示例") == ""


@given(文本, 文本, 语种, 语种)
def test_DeepL保留文本并转换语言代码(原文, 译文, 源语言, 目标语言):
    客户端 = Mock()
    客户端.post.return_value.json.return_value = {
        "result": {"texts": [{"text": 译文}, {"text": "备选"}]}
    }
    with patch.object(DeepL, "requests", 客户端):
        assert DeepL.DeepL翻译(原文, 源语言, 目标语言) == 译文
    参数 = json.loads(客户端.post.call_args.kwargs["data"])["params"]
    assert [条目["text"] for 条目 in 参数["texts"]] == [原文]
    assert 参数["lang"] == {
        "source_lang_user_selected": 源语言.upper(),
        "target_lang": 目标语言.upper(),
    }


非文本 = st.one_of(st.none(), st.integers(), st.booleans(), st.just([]), st.just({}))
空结果 = st.one_of(
    非文本,
    st.fixed_dictionaries({"result": 非文本}),
    st.fixed_dictionaries(
        {
            "result": st.fixed_dictionaries(
                {
                    "texts": st.one_of(
                        非文本,
                        st.lists(非文本, max_size=3),
                        st.lists(st.fixed_dictionaries({"text": 非文本}), max_size=2),
                    )
                }
            )
        }
    ),
)


@given(空结果)
@example({"result": {"texts": []}})
@example({"result": {"texts": [{"text": None}]}})
def test_DeepL未提取到译文的不同形式等价(响应):
    """缺字段、空列表和 null 均沿用历史空字符串返回值。"""
    客户端 = Mock()
    客户端.post.return_value.json.return_value = 响应
    with patch.object(DeepL, "requests", 客户端):
        assert DeepL.DeepL翻译("示例") == ""


@given(文本, 语种, 语种)
@example("你 & 我 = 100% + 🍵 #?\n新行", "zh", "de")
def test_查询参数还原全部字符且不影响其他字段(原文, 源语言, 目标语言):
    客户端 = Mock()
    客户端.utils.quote = quote
    客户端.get.return_value.json.return_value = {"success": True, "data": {"translateText": 原文}}
    with patch.object(阿里云免费, "requests", 客户端):
        assert 阿里云免费.阿里云翻译2(原文, 源语言, 目标语言) == 原文
    地址 = urlsplit(客户端.get.call_args.args[0])
    assert 地址.scheme == "https"
    assert parse_qs(地址.query, keep_blank_values=True) == {
        "domain": ["general"],
        "query": [原文],
        "srcLang": [源语言],
        "tgtLang": [目标语言],
    }
