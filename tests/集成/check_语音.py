"""用手工准备的本地模型和短录音做端到端测试，不下载文件，不输出转写内容。"""

import argparse
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory


def 仅离线(事件, 参数):
    if 事件 in {"socket.connect", "socket.sendto", "socket.getaddrinfo", "socket.bind"}:
        raise AssertionError(f"离线识别不应联网，收到 {事件}")


def 检查(模型: str, 目录: Path, 录音: Path) -> None:
    from pyefun.人工智能 import 生成字幕, 离线语音识别

    with wave.open(str(录音), "rb") as 输入:
        assert 输入.getparams()[:3] == (1, 2, 16000)
        时长 = 输入.getnframes() / 16000
        assert 1 <= 时长 <= 12, "请使用 1 至 12 秒有说话声的样本"
        声音 = 输入.readframes(输入.getnframes())
    with TemporaryDirectory() as 临时:
        路径 = Path(临时) / "双段.wav"
        with wave.open(str(路径), "wb") as 输出:
            输出.setparams((1, 2, 16000, 0, "NONE", ""))
            输出.writeframes(声音 + bytes(2 * 16000 * 2) + 声音)
        识别器 = 离线语音识别(目录, 模型=模型)
        片段 = 识别器.识别(路径)
        assert len(片段) >= 2
        assert all(0 <= 段.开始时间 < 段.结束时间 <= 时长 * 2 + 2 for 段 in 片段)
        assert 片段[0].结束时间 < 时长 + 1 < 片段[-1].开始时间
        for 后缀 in ("srt", "vtt"):
            目标 = 路径.with_suffix("." + 后缀)
            字幕 = 生成字幕(片段, 目标)
            assert 字幕 == 目标.read_text(encoding="utf-8")
            assert 字幕.count("-->") == len(片段)
        assert 识别器.转文字(录音).strip()
        print(模型, "离线识别、分段与字幕验证通过")


if __name__ == "__main__":
    解析器 = argparse.ArgumentParser(description=__doc__)
    解析器.add_argument("模型")
    解析器.add_argument("模型目录", type=Path)
    解析器.add_argument("录音", type=Path)
    配置 = 解析器.parse_args()
    sys.addaudithook(仅离线)
    检查(配置.模型, 配置.模型目录, 配置.录音)
