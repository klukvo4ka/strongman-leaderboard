import time
import threading
import config

if not config.MOCK_MODE:
    import RPi.GPIO as GPIO


class UnlockController:
    def __init__(self):
        if not config.MOCK_MODE:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(config.UNLOCK_GPIO_PIN, GPIO.OUT)
            GPIO.output(config.UNLOCK_GPIO_PIN, GPIO.LOW)
        else:
            self.mock = True

    def _pulse(self):
        if not config.MOCK_MODE:
            GPIO.output(config.UNLOCK_GPIO_PIN, GPIO.HIGH)
            time.sleep(config.UNLOCK_PULSE_DURATION)
            GPIO.output(config.UNLOCK_GPIO_PIN, GPIO.LOW)
        else:
            print("UNLOCK PULSE SENT")

    def unlock(self):
        t = threading.Thread(target=self._pulse, daemon=True)
        t.start()

    def cleanup(self):
        if not config.MOCK_MODE:
            GPIO.cleanup()
