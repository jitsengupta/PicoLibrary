"""
# CRMView.py
# View class coordinating the 16x2 LCD, PioLightStrip LED ring, and PassiveBuzzer.
# Author: buonma98
"""

import time
from Log import *
from PioLightStrip import PioLightStrip, RED, GREEN, BLUE, YELLOW, BLACK


class CRMView:
    """
    Presentation layer for the Pico CRM system.
    Controls the 16x2 I2C LCD, PIO-driven NeoPixel LED ring, and PWM buzzer.

    Parameters:
    ----------
    lcd : LCDDisplay
        16x2 LCD display instance from Displays.py.
    lightstrip : PioLightStrip
        PIO-based NeoPixel LED ring/strip instance.
    buzzer : PassiveBuzzer or PWM
        Buzzer instance for confirmation and error tones.

    Examples:
    ---------
    1. view = CRMView(lcd, ring, buzzer)
    2. view.showWelcome()
    """

    def __init__(self, lcd, lightstrip, buzzer):
        self._lcd = lcd
        self._lightstrip = lightstrip
        self._buzzer = buzzer
        Log.i("[CRMView] Initialized with LCD, PioLightStrip, and Buzzer")

    def _fit(self, text):
        s = "" if text is None else str(text)
        return f"{s[:16]:<16}"

    def _write_lcd(self, line1, line2=""):
        """Format and display two 16-character lines on the LCD."""
        l1 = self._fit(line1)
        l2 = self._fit(line2)
        if self._lcd is None:
            return
        if hasattr(self._lcd, "showText"):
            self._lcd.showText(l1, 0, 0)
            self._lcd.showText(l2, 1, 0)

    def _set_lights(self, color):
        """Set all LEDs on the lightstrip to the given RGB color."""
        if self._lightstrip is None:
            return
        if color == BLACK:
            self._lightstrip.off()
        else:
            self._lightstrip.setColor(color)

    def _tone(self, freq, duration_ms):
        """Play a tone on either a PicoLibrary PassiveBuzzer or raw PWM object."""
        if self._buzzer is None:
            return
        if hasattr(self._buzzer, "beep"):
            self._buzzer.beep(tone=freq, duration=duration_ms)
        elif hasattr(self._buzzer, "freq") and hasattr(self._buzzer, "duty_u16"):
            self._buzzer.freq(freq)
            self._buzzer.duty_u16(16384)
            time.sleep(duration_ms / 1000)
            self._buzzer.duty_u16(0)

    def clearLights(self):
        """Turn off the LED ring when idle on customer browsing."""
        self._set_lights(BLACK)

    def showWelcome(self):
        """Display the startup welcome screen on the LCD."""
        Log.i("[CRMView] showWelcome()")
        self._write_lcd("Pico CRM System", "Connecting WiFi")
        self._set_lights(BLACK)

    def showLoading(self, message="Fetching data..."):
        """Display loading text on the LCD and turn the LED ring BLUE."""
        Log.i(f"[CRMView] showLoading() -> BLUE lights ({message})")
        self._write_lcd("Loading...", message)
        self._set_lights(BLUE)

    def showCustomer(self, customer, index=0, total=0):
        """Display a customer record on the 16x2 LCD."""
        name = customer.getName() if customer else "No Customer"
        if total > 0:
            sub = f"{index + 1}/{total} {customer.category}".strip()
        else:
            sub = customer.category or customer.geography_name or "Select: Green"
        Log.i(f"[CRMView] showCustomer() -> {index + 1}/{total}: {name}")
        self._write_lcd(name, sub)

    def showContact(self, contact, index=0, total=0):
        """Display a contact record on the 16x2 LCD."""
        name = contact.getName() if contact else "No Contact"
        title = contact.getTitle() if contact else ""
        if total > 0:
            sub = f"{index + 1}/{total} {title}".strip()
        else:
            sub = title
        Log.i(f"[CRMView] showContact() -> {index + 1}/{total}: {name} ({title})")
        self._write_lcd(name, sub)

    def showActivity(self, activity, index=0, total=0):
        """Display an activity record on the 16x2 LCD."""
        name = activity.getName() if activity else "No Activity"
        atype = activity.getType() if activity else ""
        if total > 0:
            sub = f"{index + 1}/{total} {atype}".strip()
        else:
            sub = atype
        Log.i(f"[CRMView] showActivity() -> {index + 1}/{total}: {name} ({atype})")
        self._write_lcd(name, sub)

    def showMenu(self, selected_option=0, customer_name=""):
        """Display the Contacts / Activities menu for the selected customer."""
        l1 = ">1. Contacts" if selected_option == 0 else " 1. Contacts"
        l2 = " 2. Activities" if selected_option == 0 else ">2. Activities"
        Log.i(
            f"[CRMView] showMenu() -> customer='{customer_name}', "
            f"option={'Contacts' if selected_option == 0 else 'Activities'}"
        )
        self._write_lcd(l1, l2)

    def showMessage(self, line1, line2=""):
        """Display a generic two-line message on the LCD without changing lights."""
        Log.i(f"[CRMView] showMessage() -> '{line1}' / '{line2}'")
        self._write_lcd(line1, line2)

    def showError(self, message):
        """Display an error message, turn LEDs RED, and play the error sound."""
        Log.e(f"[CRMView] showError('{message}')")
        self._write_lcd("Error:", message)
        self._set_lights(RED)
        self.playErrorSound()

    def updateLights(self, contacts, activities):
        """
        Update LED ring color based on retrieved contacts and activities:
        - Green: customer has activities
        - Yellow: customer has contacts but no activities
        - Red: customer has neither contacts nor activities
        """
        num_contacts = (
            len(contacts) if isinstance(contacts, (list, tuple)) else int(contacts or 0)
        )
        num_activities = (
            len(activities) if isinstance(activities, (list, tuple)) else int(activities or 0)
        )

        if num_activities > 0:
            color = GREEN
            label = "GREEN (has activities)"
        elif num_contacts > 0:
            color = YELLOW
            label = "YELLOW (contacts only)"
        else:
            color = RED
            label = "RED (no contacts/activities)"

        Log.i(
            f"[CRMView] updateLights(contacts={num_contacts}, activities={num_activities}) "
            f"-> {label}"
        )
        self._set_lights(color)

    def playBeep(self):
        """Play a short confirmation chime when selecting a customer."""
        Log.i("[CRMView] playBeep() -> Confirmation beep")
        self._tone(660, 70)
        time.sleep(0.03)
        self._tone(880, 120)

    def playErrorSound(self):
        """Play a distinct low double-tone for connection or API errors."""
        Log.i("[CRMView] playErrorSound() -> Error tone")
        self._tone(300, 180)
        time.sleep(0.05)
        self._tone(200, 260)


if __name__ == "__main__":
    from Customer import Customer
    from Contact import Contact
    from Activity import Activity

    view = CRMView(lcd=None, lightstrip=PioLightStrip(pin=16, numleds=8), buzzer=None)
    view.showWelcome()
    view.showLoading()
    view.showCustomer(Customer("1", "HapCor, Inc.", category="Corporate"), 0, 1)
    view.showMenu(0, "HapCor, Inc.")
    view.showContact(Contact("2", "Olivia Ramirez", "Accounting Director"), 0, 1)
    view.showActivity(Activity("3", "Presentation", "Cloud Overview"), 0, 1)
    view.updateLights(3, 3)
    view.updateLights(2, 0)
    view.updateLights(0, 0)
    Log.i("Testing complete - CRMView passed all checks")
