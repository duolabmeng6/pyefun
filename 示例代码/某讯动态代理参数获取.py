"""根据服务商接口约定组装代理参数。只生成参数，不发送请求或输出认证信息。"""

import hashlib
import os
import time


def 获取转发代理参数() -> tuple[dict[str, str], str]:
    """从当前进程读取服务地址和认证信息，返回代理映射及认证头的值。"""
    订单号 = os.environ["PROXY_ORDER_NO"]
    密钥 = os.environ["PROXY_SECRET"]
    地址 = os.environ["PROXY_URL"]
    时间戳 = int(time.time())
    原文 = f"orderno={订单号},secret={密钥},timestamp={时间戳}"
    签名 = hashlib.md5(原文.encode()).hexdigest().upper()
    认证 = f"sign={签名}&orderno={订单号}&timestamp={时间戳}"
    return {"http": 地址, "https": 地址}, 认证


if __name__ == "__main__":
    print("配置 PROXY_URL、PROXY_ORDER_NO 和 PROXY_SECRET 后，可调用获取转发代理参数。")
