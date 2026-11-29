"""
# Customer.py
# Entity class representing an Oracle CRM Customer record.
# Author: buonma98
"""

from Log import *


class Customer:
    """
    Represents a CRM customer retrieved from the Oracle REST API.

    Parameters:
    ----------
    id : str
        Unique customer identifier preserved as a string to prevent digit loss.
    customer_name : str
        Name of the customer.
    category : str, optional
        Customer category (default: "")
    category_description : str, optional
        Description of the category (default: "")
    geography_name : str, optional
        Geographic region (default: "")
    type : str, optional
        Customer type/status (default: "")

    Examples:
    ---------
    1. cust = Customer("128921367359463255259192874382471653779", "HapCor, Inc.")
    2. print(cust.getId(), cust.getName())
    """

    def __init__(
        self,
        id,
        customer_name,
        category="",
        category_description="",
        geography_name="",
        type="",
    ):
        self._id = str(id) if id is not None else ""
        self._customer_name = str(customer_name) if customer_name is not None else "Unknown"
        self._category = str(category) if category is not None else ""
        self._category_description = (
            str(category_description) if category_description is not None else ""
        )
        self._geography_name = str(geography_name) if geography_name is not None else ""
        self._type = str(type) if type is not None else ""

    @property
    def id(self):
        return self._id

    @property
    def customer_name(self):
        return self._customer_name

    @property
    def category(self):
        return self._category

    @property
    def category_description(self):
        return self._category_description

    @property
    def geography_name(self):
        return self._geography_name

    @property
    def type(self):
        return self._type

    def getId(self):
        """Return the full customer ID string without losing digits."""
        return self._id

    def getName(self):
        """Return the customer name."""
        return self._customer_name

    def __str__(self):
        return f"Customer(id={self._id}, name={self._customer_name})"


if __name__ == "__main__":
    c = Customer(
        id="128921367359463255259192874382471653779",
        customer_name="HapCor, Inc.",
        category="Corporate",
        category_description="Small, Medium and Big Companies",
        geography_name="North America",
        type="Proof of Concept (PoC)",
    )
    assert c.getId() == "128921367359463255259192874382471653779"
    assert c.getName() == "HapCor, Inc."
    Log.i(f"Customer test: {c}")
    Log.i("Testing complete - Customer passed all checks")
