"""分类预测的预处理、类别排序与输出映射。"""

from unittest.mock import Mock

import pytest


def test_预处理与类别(tmp_path):
    np = pytest.importorskip("numpy")
    from pyefun.人工智能 import ONNX分类模型推理 as onnx

    data = onnx.输入图像预处理(np.zeros((3, 224, 224), dtype=np.uint8))
    assert data.shape == (1, 3, 224, 224)
    assert data.dtype == np.float32
    assert data[0, 0, 0, 0] == pytest.approx(-0.485 / 0.229)
    with pytest.raises(ValueError):
        onnx.输入图像预处理(np.zeros((3, 1, 1)))
    assert onnx.softmax(np.array([10000, 10000])).tolist() == [0.5, 0.5]
    labels = tmp_path / "标签.txt"
    labels.write_text("黑\n白\n", encoding="utf-8")
    model = onnx.分类模型.__new__(onnx.分类模型)
    model.标签数据 = onnx.加载标签数据(labels)
    model.result = [0.2, 0.8]
    assert model.取top1() == 1
    assert model.取top5()[1] == ["白", "黑"]


def test_分类推理(tmp_path):
    pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    Image = pytest.importorskip("PIL.Image")
    from pyefun.人工智能 import ONNX分类模型推理 as onnx

    img = tmp_path / "白色.png"
    Image.new("RGB", (20, 20), "white").save(img)
    model = onnx.分类模型.__new__(onnx.分类模型)
    model.标签数据 = ["黑", "白"]
    model.模型 = Mock()
    tensor = Mock()
    tensor.name = "pixel_values"
    model.模型.get_inputs.return_value = [tensor]
    model.模型.run.return_value = [onnx.np.array([[0.1, 0.9]])]
    assert model.预测(img) == (1, "白")
    assert "pixel_values" in model.模型.run.call_args.kwargs["input_feed"]


def 示例_预测(模型文件路径: str, 标签文件路径: str, 图片路径: str) -> tuple:
    """手工指定本地模型、标签与图片后返回首选类别与前五名。"""
    from pyefun.人工智能.ONNX分类模型推理 import 分类模型

    model = 分类模型(模型文件路径, 标签文件路径)
    return model.预测(图片路径), model.取top5()
