import time
import config
import storage

PENDING_UNLOCKS = {}


def handle_wechat_notify(data: dict):
    payment_id = data["out_trade_no"]
    if data.get("result_code") == "SUCCESS":
        storage.confirm_payment(payment_id)
        PENDING_UNLOCKS[payment_id] = time.time() + 60
    return {"return_code": "SUCCESS", "return_msg": "OK"}


def handle_alipay_notify(data: dict):
    payment_id = data["out_trade_no"]
    if data.get("trade_status") == "TRADE_SUCCESS":
        storage.confirm_payment(payment_id)
        PENDING_UNLOCKS[payment_id] = time.time() + 60
    return {"code": "10000"}


def mock_payment_success(payment_id):
    storage.confirm_payment(payment_id)
    PENDING_UNLOCKS[payment_id] = time.time() + 60
    return True


def consume_unlock(payment_id):
    expires_at = PENDING_UNLOCKS.get(payment_id)
    if expires_at is not None and time.time() <= expires_at:
        del PENDING_UNLOCKS[payment_id]
        return True
    return False


if __name__ == "__main__":
    storage.init_db()
    player = storage.get_or_create_player("WebhookTestUser")
    payment_id = storage.create_payment(player["id"], "wechat")
    mock_payment_success(payment_id)
    print(consume_unlock(payment_id))
    print(consume_unlock(payment_id))
