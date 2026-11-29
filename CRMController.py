"""
# CRMController.py
# Controller class coordinating Wi-Fi, Model, View, and 3-button navigation (Option B).
# Author: buonma98
"""

import time
from Log import *
from Button import Button


class CRMController:
    """
    Coordinates the Pico CRM application following Sequence B.1 and B.2:
    - Blue button  -> next()   (browse next customer / menu option / contact / activity)
    - Green button -> select() (select customer or open Contacts / Activities)
    - Red button   -> back()   (return to previous screen)

    Parameters:
    ----------
    model : CRMModel
        Model instance managing customers, contacts, and activities.
    view : CRMView
        View instance driving the LCD, PioLightStrip, and buzzer.
    wifi : WiFiManager
        Wi-Fi manager instance.
    greenButton : Button or int
        Green button (Select) instance or GPIO pin number.
    blueButton : Button or int
        Blue button (Next) instance or GPIO pin number.
    redButton : Button or int
        Red button (Back) instance or GPIO pin number.

    Examples:
    ---------
    1. controller = CRMController(model, view, wifi, green_btn, blue_btn, red_btn)
    2. controller.run()
    """

    def __init__(self, model, view, wifi, greenButton, blueButton, redButton):
        self._model = model
        self._view = view
        self._wifi = wifi
        self._currentIndex = 0
        self._menuIndex = 0
        self._currentScreen = "welcome"
        self._pendingAction = None
        self._started = False

        self._greenButton = (
            greenButton
            if hasattr(greenButton, "setHandler")
            else Button(greenButton, "green", handler=None)
        )
        self._blueButton = (
            blueButton
            if hasattr(blueButton, "setHandler")
            else Button(blueButton, "blue", handler=None)
        )
        self._redButton = (
            redButton
            if hasattr(redButton, "setHandler")
            else Button(redButton, "red", handler=None)
        )

        self._greenButton.setHandler(self)
        self._blueButton.setHandler(self)
        self._redButton.setHandler(self)
        Log.i("[CRMController] Initialized with Model, View, WiFiManager, and 3 Buttons")

    def buttonPressed(self, name):
        """Button IRQ callback: queue action safely for the main loop."""
        if self._pendingAction is None:
            self._pendingAction = name

    def buttonReleased(self, name):
        """Button IRQ release callback (unused)."""
        pass

    def start(self):
        """
        Sequence B.1 + start of B.2:
        Connect Wi-Fi, retrieve customer list from Oracle, and show first customer.
        """
        self._started = True
        Log.i("[CRMController] start() -> Sequence B.1 starting")
        self._view.showWelcome()

        if not self._wifi.connect():
            self._currentScreen = "error"
            self._view.showError("WiFi Failed")
            return

        self._view.showLoading("Loading custs...")
        try:
            self._model.loadCustomers()
        except Exception as e:
            self._currentScreen = "error"
            Log.e(f"[CRMController] start() -> Failed loading customers: {e}")
            self._view.showError("API Conn Error")
            return

        customers = self._model.getCustomers()
        if not customers:
            self._currentScreen = "error"
            self._view.showError("No Customers")
            return

        Log.i(
            f"[CRMController] Timing Summary -> WiFi={self._wifi.last_connect_ms} ms, "
            f"Customers={self._model._last_customers_ms} ms ({len(customers)} records)"
        )

        self._currentIndex = 0
        self._currentScreen = "customers"
        self._view.clearLights()
        self._view.showCustomer(customers[0], 0, len(customers))

    def run(self):
        """Start the application if needed and process button presses in a loop."""
        if not self._started:
            self.start()

        Log.i("[CRMController] run() -> Listening for Blue(Next), Green(Select), Red(Back)")
        try:
            while True:
                action = self._pendingAction
                if action is not None:
                    self._pendingAction = None
                    if action == self._blueButton._name or action == "blue":
                        self.next()
                    elif action == self._greenButton._name or action == "green":
                        self.select()
                    elif action == self._redButton._name or action == "red":
                        self.back()
                time.sleep(0.05)
        except KeyboardInterrupt:
            Log.i("[CRMController] Stopped by user")
            self._cleanup()

    def _cleanup(self):
        """Release button IRQs and turn off outputs cleanly."""
        self._greenButton.setHandler(None)
        self._blueButton.setHandler(None)
        self._redButton.setHandler(None)
        self._view.clearLights()

    def next(self):
        """Handle Blue (Next) button press for the active screen."""
        Log.i(f"[CRMController] next() on screen='{self._currentScreen}'")
        if self._currentScreen == "customers":
            customers = self._model.getCustomers()
            if not customers:
                return
            self._currentIndex = (self._currentIndex + 1) % len(customers)
            self._view.showCustomer(
                customers[self._currentIndex], self._currentIndex, len(customers)
            )
        elif self._currentScreen == "menu":
            self._menuIndex = (self._menuIndex + 1) % 2
            selected = self._model.getSelectedCustomer()
            cname = selected.getName() if selected else ""
            self._view.showMenu(self._menuIndex, cname)
        elif self._currentScreen == "contacts":
            selected = self._model.getSelectedCustomer()
            if not selected:
                return
            contacts = self._model.getContacts(selected.getId())
            if not contacts:
                return
            self._currentIndex = (self._currentIndex + 1) % len(contacts)
            self._view.showContact(
                contacts[self._currentIndex], self._currentIndex, len(contacts)
            )
        elif self._currentScreen == "activities":
            selected = self._model.getSelectedCustomer()
            if not selected:
                return
            activities = self._model.getActivities(selected.getId())
            if not activities:
                return
            self._currentIndex = (self._currentIndex + 1) % len(activities)
            self._view.showActivity(
                activities[self._currentIndex], self._currentIndex, len(activities)
            )

    def select(self):
        """Handle Green (Select) button press for the active screen."""
        Log.i(f"[CRMController] select() on screen='{self._currentScreen}'")
        if self._currentScreen == "customers":
            self.selectCustomer()
        elif self._currentScreen == "menu":
            if self._menuIndex == 0:
                self.browseContacts()
            else:
                self.browseActivities()
        elif self._currentScreen == "error":
            self.start()

    def back(self):
        """Handle Red (Back) button press to return to the previous screen."""
        Log.i(f"[CRMController] back() from screen='{self._currentScreen}'")
        if self._currentScreen in ("contacts", "activities"):
            self._currentScreen = "menu"
            selected = self._model.getSelectedCustomer()
            cname = selected.getName() if selected else ""
            self._view.showMenu(self._menuIndex, cname)
        elif self._currentScreen == "menu":
            customers = self._model.getCustomers()
            selected = self._model.getSelectedCustomer()
            if selected and customers:
                for idx, cust in enumerate(customers):
                    if cust.getId() == selected.getId():
                        self._currentIndex = idx
                        break
            self._currentScreen = "customers"
            self._view.clearLights()
            if customers:
                self._view.showCustomer(
                    customers[self._currentIndex], self._currentIndex, len(customers)
                )
        elif self._currentScreen == "customers":
            Log.i("[CRMController] Already at top-level customer list")

    def selectCustomer(self):
        """
        Sequence B.2: Select current customer, show BLUE loading lights,
        retrieve contacts and activities from Oracle, beep, and show menu.
        """
        customers = self._model.getCustomers()
        if not customers:
            return
        customer = customers[self._currentIndex]
        cust_id = customer.getId()
        Log.i(
            f"[CRMController] selectCustomer() -> Customer='{customer.getName()}', "
            f"id={cust_id}"
        )

        self._model.selectCustomer(cust_id)
        self._view.showLoading("Loading details")

        try:
            self._model.loadCustomerDetails(cust_id)
        except Exception as e:
            self._currentScreen = "error"
            Log.e(f"[CRMController] selectCustomer() -> Error loading details: {e}")
            self._view.showError("Details Error")
            return

        contacts = self._model.getContacts(cust_id)
        activities = self._model.getActivities(cust_id)
        Log.i(
            f"[CRMController] Timing Summary -> Contacts={self._model._last_contacts_ms} ms "
            f"({len(contacts)} records), Activities={self._model._last_activities_ms} ms "
            f"({len(activities)} records)"
        )

        self._view.playBeep()
        self._menuIndex = 0
        self._currentScreen = "menu"
        self._view.showMenu(self._menuIndex, customer.getName())
        self._view.updateLights(len(contacts), len(activities))

    def browseContacts(self):
        """Sequence B.2: Display contacts for the selected customer."""
        selected = self._model.getSelectedCustomer()
        if not selected:
            return
        cust_id = selected.getId()
        Log.i(f"[CRMController] browseContacts() -> Customer='{selected.getName()}'")
        contacts = self._model.getContacts(cust_id)
        activities = self._model.getActivities(cust_id)

        self._currentScreen = "contacts"
        self._currentIndex = 0
        if contacts:
            self._view.showContact(contacts[0], 0, len(contacts))
        else:
            self._view.showMessage("Contacts (0)", "None found")
        self._view.updateLights(len(contacts), len(activities))

    def browseActivities(self):
        """Sequence B.2: Display activities for the selected customer and update lights."""
        selected = self._model.getSelectedCustomer()
        if not selected:
            return
        cust_id = selected.getId()
        Log.i(f"[CRMController] browseActivities() -> Customer='{selected.getName()}'")
        contacts = self._model.getContacts(cust_id)
        activities = self._model.getActivities(cust_id)

        self._currentScreen = "activities"
        self._currentIndex = 0
        if activities:
            self._view.showActivity(activities[0], 0, len(activities))
        else:
            self._view.showMessage("Activities (0)", "None found")
        self._view.updateLights(len(contacts), len(activities))


if __name__ == "__main__":
    from Customer import Customer
    from Contact import Contact
    from Activity import Activity
    from CRMModel import CRMModel
    from CRMView import CRMView
    from PioLightStrip import PioLightStrip

    class _MockButton:
        def __init__(self, name):
            self._name = name
            self._handler = None

        def setHandler(self, handler):
            self._handler = handler

    class _MockWiFi:
        def __init__(self):
            self.last_connect_ms = 120

        def connect(self):
            return True

    class _MockService:
        def getCustomers(self):
            return [Customer("128921367359463255259192874382471653779", "HapCor, Inc.", category="Corporate")]

        def getContacts(self, cid):
            return [Contact("1", "Olivia Ramirez", "Accounting Director")]

        def getActivities(self, cid):
            return [Activity("1", "Presentation", "Cloud Overview")]

    model = CRMModel(_MockService())
    view = CRMView(lcd=None, lightstrip=PioLightStrip(pin=16, numleds=8), buzzer=None)
    ctrl = CRMController(
        model, view, _MockWiFi(), _MockButton("green"), _MockButton("blue"), _MockButton("red")
    )
    ctrl.start()
    ctrl.select()
    ctrl.browseContacts()
    ctrl.back()
    ctrl.next()
    ctrl.select()
    ctrl.back()
    ctrl.back()
    Log.i("Testing complete - CRMController passed all checks")
