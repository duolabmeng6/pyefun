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
    """保留嵌入的 HTML，仅应用于可信来源，展示前需另行处理不可信输入。"""
    return html模板.format(body=markdown.markdown(内容, extensions=["fenced_code"]))
