"""
# main.py
# Entry point for the Pico 2 W Oracle CRM application (Not So Mini Lab 4 - Option B).
# Author: buonma98
"""

from Log import *
from Displays import LCDDisplay
from PioLightStrip import PioLightStrip
from Buzzer import PassiveBuzzer
from Button import Button
from WiFiManager import WiFiManager
from CRMService import CRMService
from CRMModel import CRMModel
from CRMView import CRMView
from CRMController import CRMController

try:
    from secrets import WIFI_SSID, WIFI_PASSWORD
except ImportError:
    WIFI_SSID = "YOUR_HOTSPOT_SSID"
    WIFI_PASSWORD = "YOUR_HOTSPOT_PASSWORD"
    Log.w("[main] secrets.py not found; copy secrets_template.py to secrets.py")


def main():
    Log.i("Starting Pico 2 W Oracle CRM System (Option B)...")

    # Hardware setup (matching MiniLab3 Pico 2 W layout)
    # LCD 1602 (I2C0): SDA = GP0, SCL = GP1
    lcd = LCDDisplay(sda=0, scl=1)

    # PIO-driven WS2812 LED ring (8 LEDs): DIN = GP16
    lightstrip = PioLightStrip(pin=16, numleds=8, brightness=0.2)

    # Passive Buzzer: GP6
    buzzer = PassiveBuzzer(pin=6, name="buzzer")

    # Three pushbuttons (pull-up to GND):
    # Green = GP13 (Select), Yellow = GP14 (Back), Blue = GP15 (Next)
    green_btn = Button(13, "green", handler=None)
    yellow_btn = Button(14, "yellow", handler=None)
    blue_btn = Button(15, "blue", handler=None)

    # MVC & Services
    wifi = WiFiManager(ssid=WIFI_SSID, password=WIFI_PASSWORD)
    service = CRMService()
    model = CRMModel(service=service)
    view = CRMView(lcd=lcd, lightstrip=lightstrip, buzzer=buzzer)
    controller = CRMController(
        model=model,
        view=view,
        wifi=wifi,
        greenButton=green_btn,
        blueButton=blue_btn,
        redButton=yellow_btn,
    )

    controller.run()


if __name__ == "__main__":
    main()
