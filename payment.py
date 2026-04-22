import qrcode
import io
import base64
import time
import uuid
import hashlib
import config


def _mock_wechat_qr(payment_id):
    return {
        "code_url": "weixin://wxpay/bizpayurl?pr=mock_" + payment_id[:8],
        "prepay_id": "mock_prepay_" + payment_id[:8],
    }


def _mock_alipay_qr(payment_id):
    return {
        "qr_code": "https://qr.alipay.com/mock_" + payment_id[:8],
    }


def generate_qr_image(url):
    qr = qrcode.QRCode(version=2, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def create_wechat_order(payment_id, player_nickname):
    if config.MOCK_MODE:
        result = _mock_wechat_qr(payment_id)
        return {
            "payment_id": payment_id,
            "provider": "wechat",
            "qr_base64": generate_qr_image(result["code_url"]),
            "code_url": result["code_url"],
            "expires_at": time.time() + 300,
        }
    raise NotImplementedError("WeChat Pay real mode not configured")


def create_alipay_order(payment_id, player_nickname):
    if config.MOCK_MODE:
        result = _mock_alipay_qr(payment_id)
        return {
            "payment_id": payment_id,
            "provider": "alipay",
            "qr_base64": generate_qr_image(result["qr_code"]),
            "qr_code": result["qr_code"],
            "expires_at": time.time() + 300,
        }
    raise NotImplementedError("Alipay real mode not configured")


if __name__ == "__main__":
    fake_id = str(uuid.uuid4())
    for order in [create_wechat_order(fake_id, "TestUser"), create_alipay_order(fake_id, "TestUser")]:
        print("payment_id:", order["payment_id"])
        print("provider:", order["provider"])
        print("expires_at:", order["expires_at"])
        qr_key = "qr_base64"
        print("qr_base64[:40]:", order[qr_key][:40])
        print()
