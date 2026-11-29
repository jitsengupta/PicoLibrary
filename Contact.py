"""
# Contact.py
# Entity class representing an Oracle CRM Contact associated with a customer.
# Author: buonma98
"""

from Log import *


class Contact:
    """
    Represents a customer contact retrieved from the Oracle REST API.

    Parameters:
    ----------
    id : str
        Unique contact identifier preserved as a string.
    name : str
        Full name of the contact.
    title : str, optional
        Job title of the contact (default: "")
    company : str, optional
        Company name (default: "")
    phone : str, optional
        Phone number (default: "")
    contact_type : str, optional
        Contact classification (default: "")

    Examples:
    ---------
    1. contact = Contact("128921658343311226692745384659549578216", "Olivia Ramirez", "Accounting Director")
    2. print(contact.getName(), contact.getTitle())
    """

    def __init__(self, id, name, title="", company="", phone="", contact_type=""):
        self._id = str(id) if id is not None else ""
        self._name = str(name) if name is not None else "Unknown"
        self._title = str(title) if title is not None else "No Title"
        self._company = str(company) if company is not None else ""
        self._phone = str(phone) if phone is not None else ""
        self._contact_type = str(contact_type) if contact_type is not None else ""

    @property
    def id(self):
        return self._id

    @property
    def name(self):
        return self._name

    @property
    def title(self):
        return self._title

    @property
    def company(self):
        return self._company

    @property
    def phone(self):
        return self._phone

    @property
    def contact_type(self):
        return self._contact_type

    def getId(self):
        """Return the contact ID string."""
        return self._id

    def getName(self):
        """Return the contact name."""
        return self._name

    def getTitle(self):
        """Return the contact job title."""
        return self._title

    def __str__(self):
        return f"Contact(name={self._name}, title={self._title})"


if __name__ == "__main__":
    ct = Contact(
        id="128921658343311226692745384659549578216",
        name="Olivia Ramirez",
        title="Accounting Director",
        company="HapCor, Inc.",
        phone=None,
        contact_type="Customer",
    )
    assert ct.getName() == "Olivia Ramirez"
    assert ct.getTitle() == "Accounting Director"
    assert ct.phone == ""
    Log.i(f"Contact test: {ct}")
    Log.i("Testing complete - Contact passed all checks")
