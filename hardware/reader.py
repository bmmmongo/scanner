"""
RFID reader daemon — the hardware side of the seam.

Runs on the Pi 5 with an MFRC522 wired over SPI. Reads a card UID and hands it
to the exact same record_tap() the web badges call. That's the whole daemon.

Requires hardware; will not run on a dev laptop.

    python -m hardware.reader        (from the project root)

Setup on the Pi:
    sudo raspi-config nonint do_spi 0 && sudo reboot
    pip install rpi-lgpio spidev mfrc522
    # rpi-lgpio, not RPi.GPIO — the Pi 5's RP1 chip broke the old library.
    # Don't install both; they conflict.

Wiring (3.3V, never 5V):
    SDA->pin 24  SCK->23  MOSI->19  MISO->21  GND->6  RST->22  3.3V->1
"""

from occupancy.core.db import init_db
from occupancy.board.service import record_tap


def main():
    from mfrc522 import SimpleMFRC522
    import RPi.GPIO as GPIO  # provided by rpi-lgpio on the Pi 5

    init_db()
    reader = SimpleMFRC522()
    print("Reader ready. Tap a card.")
    try:
        while True:
            uid, _ = reader.read()  # blocks until a card is present
            result = record_tap(uid)
            if result["status"] == "unknown":
                print(f"Unknown card {result['card_uid']}")
                # TODO(Dev1): red LED + buzzer here
            else:
                print(f"{result['name']} is now {result['direction']}")
                # TODO(Dev1): green LED here; debounce so one tap = one event
    finally:
        GPIO.cleanup()


if __name__ == "__main__":
    main()
