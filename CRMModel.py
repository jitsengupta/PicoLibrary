"""
# CRMModel.py
# Model class managing CRM customers, contacts, activities, and selected customer state.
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


class CRMModel:
    """
    Stores CRM domain data and delegates API retrieval to CRMService.
    Supports Option B (lazy-loading contacts and activities on customer selection)
    as well as preloadDetails() for Option A UML compatibility.

    Parameters:
    ----------
    service : CRMService
        Service object used to query the Oracle REST API.

    Examples:
    ---------
    1. model = CRMModel(CRMService())
    2. model.loadCustomers()
    """

    def __init__(self, service):
        self._service = service
        self._customers = []
        self._contacts = {}
        self._activities = {}
        self._selectedCustomer = None
        self._last_customers_ms = 0
        self._last_contacts_ms = 0
        self._last_activities_ms = 0

    @property
    def customers(self):
        return self._customers

    @property
    def contacts(self):
        return self._contacts

    @property
    def activities(self):
        return self._activities

    @property
    def selectedCustomer(self):
        return self._selectedCustomer

    @property
    def service(self):
        return self._service

    def loadCustomers(self):
        """Retrieve all customers via CRMService and store them in memory."""
        Log.i("[CRMModel] loadCustomers() -> Calling service.getCustomers()")
        t_start = _ticks_ms()
        self._customers = self._service.getCustomers()
        self._last_customers_ms = _ticks_diff(_ticks_ms(), t_start)
        Log.i(
            f"[CRMModel] loadCustomers() <- Stored {len(self._customers)} customers "
            f"(time={self._last_customers_ms} ms)"
        )

    def preloadDetails(self):
        """
        Option A helper (kept for UML class diagram compatibility).
        Not invoked in Option B.
        """
        Log.i("[CRMModel] preloadDetails() -> Preloading details for all customers")
        for customer in self._customers:
            self.loadCustomerDetails(customer.getId())

    def loadCustomerDetails(self, id):
        """
        Option B: Retrieve contacts and activities for the selected customer ID.

        Parameters:
        ----------
        id : str
            Full customer ID string.
        """
        cust_id = str(id)
        Log.i(f"[CRMModel] loadCustomerDetails({cust_id}) -> Fetching contacts & activities")

        t_c = _ticks_ms()
        contacts_list = self._service.getContacts(cust_id)
        self._last_contacts_ms = _ticks_diff(_ticks_ms(), t_c)
        self._contacts[cust_id] = contacts_list

        t_a = _ticks_ms()
        activities_list = self._service.getActivities(cust_id)
        self._last_activities_ms = _ticks_diff(_ticks_ms(), t_a)
        self._activities[cust_id] = activities_list

        Log.i(
            f"[CRMModel] loadCustomerDetails({cust_id}) <- "
            f"contacts={len(contacts_list)} ({self._last_contacts_ms} ms), "
            f"activities={len(activities_list)} ({self._last_activities_ms} ms)"
        )

    def getCustomers(self):
        """Return the list of loaded Customer objects."""
        return self._customers

    def getContacts(self, id):
        """Return the cached list of Contact objects for customer id."""
        return self._contacts.get(str(id), [])

    def getActivities(self, id):
        """Return the cached list of Activity objects for customer id."""
        return self._activities.get(str(id), [])

    def selectCustomer(self, id):
        """
        Select and store the Customer matching the given ID string.

        Parameters:
        ----------
        id : str
            Customer ID to select.
        """
        cust_id = str(id)
        for customer in self._customers:
            if customer.getId() == cust_id:
                self._selectedCustomer = customer
                Log.i(
                    f"[CRMModel] selectCustomer({cust_id}) -> "
                    f"Selected '{customer.getName()}'"
                )
                return
        self._selectedCustomer = None
        Log.w(f"[CRMModel] selectCustomer({cust_id}) -> Customer not found")

    def getSelectedCustomer(self):
        """Return the currently selected Customer, or None."""
        return self._selectedCustomer


if __name__ == "__main__":
    from Customer import Customer
    from Contact import Contact
    from Activity import Activity

    class _MockService:
        def getCustomers(self):
            return [Customer("128921367359463255259192874382471653779", "HapCor, Inc.")]

        def getContacts(self, cid):
            return [Contact("1", "Olivia Ramirez", "Accounting Director")]

        def getActivities(self, cid):
            return [Activity("1", "Presentation", "Cloud Overview")]

    m = CRMModel(_MockService())
    m.loadCustomers()
    cid = m.getCustomers()[0].getId()
    m.selectCustomer(cid)
    m.loadCustomerDetails(cid)
    assert m.getSelectedCustomer().getName() == "HapCor, Inc."
    assert len(m.getContacts(cid)) == 1
    assert len(m.getActivities(cid)) == 1
    Log.i("Testing complete - CRMModel passed all checks")
