"""
# Activity.py
# Entity class representing an Oracle CRM Activity associated with a customer.
# Author: buonma98
"""

from Log import *


class Activity:
    """
    Represents a customer activity retrieved from the Oracle REST API.

    Parameters:
    ----------
    id : str
        Unique activity identifier preserved as a string.
    activity_type : str
        Category/type of activity (e.g., Presentation, Phone Call, Meeting).
    name : str
        Activity title/name.
    description : str, optional
        Activity description (default: "")
    activity_date : str, optional
        Timestamp or date string (default: "")
    owner : str, optional
        Activity owner (default: "")
    location : str, optional
        Activity location (default: "")

    Examples:
    ---------
    1. act = Activity("1", "Presentation", "Cloud Overview", activity_date="2026-10-14T00:00:00Z")
    2. print(act.getName(), act.getType(), act.getDate())
    """

    def __init__(
        self,
        id,
        activity_type,
        name,
        description="",
        activity_date="",
        owner="",
        location="",
    ):
        self._id = str(id) if id is not None else ""
        self._activity_type = str(activity_type) if activity_type is not None else "Activity"
        self._name = str(name) if name is not None else "Untitled"
        self._description = str(description) if description is not None else ""
        self._activity_date = str(activity_date) if activity_date is not None else ""
        self._owner = str(owner) if owner is not None else ""
        self._location = str(location) if location is not None else ""

    @property
    def id(self):
        return self._id

    @property
    def activity_type(self):
        return self._activity_type

    @property
    def name(self):
        return self._name

    @property
    def description(self):
        return self._description

    @property
    def activity_date(self):
        return self._activity_date

    @property
    def owner(self):
        return self._owner

    @property
    def location(self):
        return self._location

    def getId(self):
        """Return the activity ID string."""
        return self._id

    def getName(self):
        """Return the activity name."""
        return self._name

    def getType(self):
        """Return the activity type."""
        return self._activity_type

    def getDate(self):
        """Return the activity date string."""
        return self._activity_date

    def __str__(self):
        return f"Activity(name={self._name}, type={self._activity_type}, date={self._activity_date})"


if __name__ == "__main__":
    act = Activity(
        id="3",
        activity_type="Phone Call",
        name="Lead Follow-Up",
        description="Phone specific customer",
        activity_date="2026-10-15T00:00:00Z",
        owner=None,
        location="Chicago",
    )
    assert act.getName() == "Lead Follow-Up"
    assert act.getType() == "Phone Call"
    assert act.getDate() == "2026-10-15T00:00:00Z"
    assert act.owner == ""
    Log.i(f"Activity test: {act}")
    Log.i("Testing complete - Activity passed all checks")
