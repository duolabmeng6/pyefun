"""将可信 Markdown 转换为含高亮资源引用的 HTML 文档。"""

import markdown

html模板 = """<!doctype html>
<html>
<head>
<meta charset='UTF-8'><meta name='viewport' content='width=device-width initial-scale=1'>
<title></title>
<link rel="stylesheet" href="https://unpkg.com/@highlightjs/cdn-assets@11.6.0/styles/atom-one-dark.min.css">
<script src="https://unpkg.com/@highlightjs/cdn-assets@11.6.0/highlight.min.js"></script>
<script src="https://unpkg.com/@highlightjs/cdn-assets@11.6.0/languages/go.min.js"></script>
</head>

<body>
{body}
</body>
<script>
  hljs.highlightAll();
</script>
</html>
"""


def markdown转换为html(内容: str) -> str:
    """将可信的 Markdown 排版为完整的 HTML 页面。不会过滤脚本。

    Args:
        内容: 要排版的 Markdown 源文本。输入中的 HTML 会保留。

    Examples:
        # 本例使用 Markdown，可通过 pyefun[ai] 安装。
        from pyefun.人工智能.markdown模块 import markdown转换为html

        页面 = markdown转换为html("# 今日清单")
        assert "<h1>今日清单</h1>" in 页面
    """
    return html模板.format(body=markdown.markdown(内容, extensions=["fenced_code"]))
