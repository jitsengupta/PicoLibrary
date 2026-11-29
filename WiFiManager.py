"""
# WiFiManager.py
# Manages Wi-Fi station connectivity for the Pico CRM application using PicoLibrary Net.
# Author: buonma98
"""

import time
from Log import *


def _ticks_ms():
    if hasattr(time, "ticks_ms"):
        return time.ticks_ms()
    return int(time.monotonic() * 1000)


def _ticks_diff(end, start):
    if hasattr(time, "ticks_diff"):
        return time.ticks_diff(end, start)
    return end - start


class WiFiManager:
    """
    Encapsulates Wi-Fi connection management on Raspberry Pi Pico 2 W.
    Reuses PicoLibrary's Net class while exposing connect() and isConnected()
    matching the UML diagram.

    Parameters:
    ----------
    ssid : str
        Wi-Fi network SSID.
    password : str, optional
        Wi-Fi password (None for open networks) (default: None)
    max_wait : int, optional
        Maximum seconds to wait for DHCP/IP assignment (default: 15)

    Examples:
    ---------
    1. wifi = WiFiManager("MyHotspot", "MyPassword")
    2. if wifi.connect(): print("Connected!")
    """

    def __init__(self, ssid, password=None, max_wait=15):
        self._ssid = ssid
        self._password = password
        self._max_wait = max_wait
        self._wlan = None
        self._net = None
        self._last_connect_ms = 0

        try:
            from Net import Net

            self._net = Net()
        except ImportError as e:
            Log.w(f"[WiFiManager] Net module unavailable (host test mode): {e}")

    @property
    def ssid(self):
        return self._ssid

    @property
    def wlan(self):
        return self._wlan

    @property
    def last_connect_ms(self):
        return self._last_connect_ms

    def connect(self):
        """
        Connect to the configured Wi-Fi network and measure connection time.

        Returns:
        -------
        bool : True if connected with an IP address, False otherwise.
        """
        Log.i(f"[WiFiManager] connect() -> Connecting to SSID '{self._ssid}'...")
        if not self._ssid or self._ssid == "YOUR_HOTSPOT_SSID":
            Log.e("[WiFiManager] connect() -> Wi-Fi SSID is not configured in secrets.py")
            return False

        if self._net is None:
            Log.e("[WiFiManager] connect() -> Net driver not available")
            return False

        t_start = _ticks_ms()
        try:
            self._net.connect(self._ssid, self._password, max_wait=self._max_wait)
            print("")  # Finish Net.connect's inline progress dots
            self._wlan = self._net._sta
            self._last_connect_ms = _ticks_diff(_ticks_ms(), t_start)
            ip = self._net.getLocalIp()
            Log.i(
                f"[WiFiManager] connect() -> Connected! IP={ip} "
                f"(time={self._last_connect_ms} ms)"
            )
            return True
        except Exception as e:
            print("")
            self._last_connect_ms = _ticks_diff(_ticks_ms(), t_start)
            Log.e(
                f"[WiFiManager] connect() -> Failed after {self._last_connect_ms} ms: {e}"
            )
            return False

    def isConnected(self):
        """Return True if Wi-Fi station is active and has an IP address."""
        if self._net is not None:
            return bool(self._net.isConnected())
        if self._wlan is not None and hasattr(self._wlan, "isconnected"):
            return bool(self._wlan.isconnected())
        return False


if __name__ == "__main__":
    wm = WiFiManager("TestSSID", "TestPassword")
    assert wm.ssid == "TestSSID"
    assert wm.isConnected() is False
    Log.i("Testing complete - WiFiManager passed basic checks")
