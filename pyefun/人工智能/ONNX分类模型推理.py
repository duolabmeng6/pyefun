"""使用 ONNX Runtime 对 224 × 224 RGB 输入做分类。"""

from pathlib import Path

import numpy as np


def 输入图像预处理(输入数据: np.ndarray) -> np.ndarray:
    """将 CHW 排列的 0 到 255 RGB 通道归一化，返回带批次维度的 float32 张量。

    Args:
        输入数据: 形状为 `(3, 224, 224)` 的 RGB 数组，颜色通道在前，像素取值为 0 到 255。

    Returns:
        带批次维度的数组，形状为 `(1, 3, 224, 224)`。

    Raises:
        ValueError: 数组形状与要求不符。
    """
    if 输入数据.shape != (3, 224, 224):
        raise ValueError("预期输入为 (3,224,224) RGB 图像")
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]
    return ((输入数据.astype(np.float32) / 255 - mean) / std)[None, ...]


def softmax(x: np.ndarray) -> np.ndarray:
    """展平输入并转为总和为 1 的概率向量。

    Args:
        x: 非空的有限数值数组。所有元素一起计算概率，多行输入也会合并为一组。
    """
    x = x.reshape(-1)
    最大值 = np.max(x)
    if x.dtype.kind in "iu":
        # 量化分数直接相减会回绕。64 位大整数还须先精确求差，避免转换时抹掉单位差。
        if x.dtype.itemsize == 8:
            峰值 = int(最大值)
            差值 = np.fromiter((int(分数) - 峰值 for 分数 in x), dtype=np.float64, count=x.size)
        else:
            差值 = np.subtract(x, 最大值, dtype=np.float64)
    else:
        差值 = x - 最大值
    exp = np.exp(差值)
    return exp / exp.sum()


def 加载标签数据(标签文件路径: str | Path) -> list[str]:
    """按行读取 UTF-8 标签，保留中间的空标签。

    Args:
        标签文件路径: UTF-8 文本文件，一行对应一个类别，第一行对应索引 0。
    """
    return Path(标签文件路径).read_text(encoding="utf-8").splitlines()


class 分类模型:
    """加载单输入的图像分类模型，可选提供每行一个类别的标签文件。"""

    def __init__(self, 模型文件路径: str, 标签文件路径: str = "") -> None:
        """载入本地模型。传入标签文件后，预测结果中还会显示类别名称。

        Args:
            模型文件路径: ONNX 模型的本地路径。模型应接受形状为 `(1, 3, 224, 224)` 的浮点输入。
            标签文件路径: 按模型输出顺序排列的 UTF-8 标签文件。省略时仍可取类别索引。
        """
        import onnxruntime

        self.标签数据 = 加载标签数据(标签文件路径) if 标签文件路径 else []
        self.模型 = onnxruntime.InferenceSession(str(模型文件路径))

    def 预测(self, 图片路径: str) -> tuple[int, str]:
        """缩放图片并返回概率最高的类别索引及标签，缺少标签时返回空串。

        Args:
            图片路径: OpenCV 能解码的本地图片路径。输入会被缩放至 224 × 224 像素。

        Returns:
            第一个值是从 0 开始的类别索引，第二个值是对应的标签。

        Raises:
            ValueError: 无法将文件解码为图片。
        """
        import cv2

        image = cv2.imdecode(np.fromfile(图片路径, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("无法解码图片")
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        tensor = 输入图像预处理(cv2.resize(rgb, (224, 224)).transpose(2, 0, 1))
        output = self.模型.run(
            output_names=None, input_feed={self.模型.get_inputs()[0].name: tensor}
        )
        self.result = softmax(output[0]).tolist()
        idx = self.取top1()
        return idx, self.标签数据[idx] if idx < len(self.标签数据) else ""

    def 取top1(self) -> int:
        """读取最近一次预测的最高概率类别索引。首次调用前须先运行 `预测`。"""
        return int(np.argmax(self.result))

    def 取top5(self) -> tuple[np.ndarray, list[str]]:
        """按概率降序取最近一次预测的前五个索引及已知标签。标签缺失时，标签列表可能比索引列表短。"""
        indices = np.argsort(self.result)[::-1][:5]
        return indices, [self.标签数据[i] for i in indices if i < len(self.标签数据)]
