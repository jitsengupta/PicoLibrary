"""
# CRMService.py
# REST API client communicating with Oracle ORDS endpoints for the Pico CRM system.
# Author: buonma98
"""

import gc
import json
import time
from Log import *
from Customer import Customer
from Contact import Contact
from Activity import Activity


def _ticks_ms():
    if hasattr(time, "ticks_ms"):
        return time.ticks_ms()
    return int(time.monotonic() * 1000)


def _ticks_diff(end, start):
    if hasattr(time, "ticks_diff"):
        return time.ticks_diff(end, start)
    return end - start


def _preserve_large_ids(raw_json):
    """
    Convert unquoted numeric JSON values for "id" fields into JSON strings
    so 39-digit Oracle IDs never lose precision on MicroPython.
    """
    out = []
    i = 0
    n = len(raw_json)
    in_string = False
    escaped = False

    while i < n:
        ch = raw_json[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            # Check if this key is exactly "id" followed by ':' and unquoted digits
            if raw_json.startswith('"id"', i):
                j = i + 4
                while j < n and raw_json[j] in " \t\r\n":
                    j += 1
                if j < n and raw_json[j] == ":":
                    k = j + 1
                    while k < n and raw_json[k] in " \t\r\n":
                        k += 1
                    if k < n and raw_json[k].isdigit():
                        m = k
                        while m < n and raw_json[m].isdigit():
                            m += 1
                        out.append(raw_json[i:k])
                        out.append('"')
                        out.append(raw_json[k:m])
                        out.append('"')
                        i = m
                        continue
            in_string = True
            out.append(ch)
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


class CRMService:
    """
    Handles HTTP GET requests to the Oracle REST API, including pagination,
    null-safe field parsing, and full-precision ID preservation.

    Parameters:
    ----------
    baseURL : str, optional
        Base Oracle ORDS URL
        (default: "https://iacademy.oracle.com/ords/ism6205/customer")
    timeout : int, optional
        HTTP request timeout in seconds (default: 15)

    Examples:
    ---------
    1. service = CRMService()
    2. customers = service.getCustomers()
    """

    DEFAULT_BASE_URL = "https://iacademy.oracle.com/ords/ism6205/customer"

    def __init__(self, baseURL=DEFAULT_BASE_URL, timeout=15):
        self._baseURL = baseURL.rstrip("/")
        self._timeout = timeout
        self._last_error = None
        self._last_request_ms = 0

    @property
    def baseURL(self):
        return self._baseURL

    @property
    def last_error(self):
        return self._last_error

    @property
    def last_request_ms(self):
        return self._last_request_ms

    def _http_get_text(self, url):
        """
        Perform HTTP GET using urequests (MicroPython) with urllib fallback on CPython.
        Returns (status_code, raw_text).
        """
        try:
            import urequests as requests

            response = requests.get(url, timeout=self._timeout)
            try:
                status = response.status_code
                raw_text = response.text
                return status, raw_text
            finally:
                response.close()
        except ImportError:
            import urllib.request
            import urllib.error

            req = urllib.request.Request(url, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=self._timeout) as resp:
                    return resp.status, resp.read().decode("utf-8")
            except urllib.error.HTTPError as err:
                return err.code, err.read().decode("utf-8", "ignore")

    def _request(self, endpoint):
        """
        Execute a GET request to an endpoint or full URL and parse JSON safely.

        Parameters:
        ----------
        endpoint : str
            Relative path (e.g., "/get_customers") or full URL.

        Returns:
        -------
        dict or None : Parsed JSON dictionary, or None on error.
        """
        if endpoint.startswith("http://") or endpoint.startswith("https://"):
            url = endpoint
        else:
            path = endpoint if endpoint.startswith("/") else "/" + endpoint
            url = self._baseURL + path

        self._last_error = None
        Log.i(f"[CRMService] _request() -> GET {url}")
        t_start = _ticks_ms()

        try:
            status, raw_text = self._http_get_text(url)
            elapsed = _ticks_diff(_ticks_ms(), t_start)

            if status < 200 or status >= 300:
                self._last_error = f"HTTP {status}"
                Log.e(f"[CRMService] _request() <- HTTP {status} in {elapsed} ms")
                return None

            if not raw_text:
                self._last_error = "Empty response"
                Log.e(f"[CRMService] _request() <- Empty body in {elapsed} ms")
                return None

            safe_text = _preserve_large_ids(raw_text)
            raw_text = None
            data = json.loads(safe_text)
            safe_text = None
            gc.collect()

            if not isinstance(data, dict):
                self._last_error = "Invalid JSON object"
                Log.e("[CRMService] _request() <- Unexpected JSON root type")
                return None

            count = len(data.get("items", [])) if isinstance(data.get("items"), list) else 0
            has_more = bool(data.get("hasMore", False))
            Log.i(
                f"[CRMService] _request() <- HTTP {status}, items={count}, "
                f"hasMore={has_more}, time={elapsed} ms"
            )
            return data
        except Exception as e:
            elapsed = _ticks_diff(_ticks_ms(), t_start)
            self._last_error = str(e)
            Log.e(f"[CRMService] _request() <- Error after {elapsed} ms: {e}")
            return None

    def _fetch_all_items(self, endpoint, label):
        """
        Fetch all paginated items from an Oracle ORDS endpoint.
        Raises RuntimeError on connection/HTTP/JSON error; returns [] if valid empty list.
        """
        all_items = []
        next_target = endpoint
        page = 0
        max_pages = 50
        t_total_start = _ticks_ms()

        while next_target and page < max_pages:
            page += 1
            data = self._request(next_target)
            if data is None:
                raise RuntimeError(self._last_error or f"Failed retrieving {label}")

            items = data.get("items")
            if items is None:
                raise RuntimeError(f"Invalid response: missing 'items' for {label}")

            all_items.extend(items)

            if data.get("hasMore"):
                next_href = None
                for link in data.get("links", []):
                    if isinstance(link, dict) and link.get("rel") == "next":
                        next_href = link.get("href")
                        break
                if not next_href:
                    offset = int(data.get("offset") or 0)
                    limit = int(data.get("limit") or len(items) or 25)
                    sep = "&" if "?" in endpoint else "?"
                    next_href = f"{endpoint}{sep}offset={offset + limit}"
                next_target = next_href
            else:
                next_target = None

        self._last_request_ms = _ticks_diff(_ticks_ms(), t_total_start)
        Log.i(
            f"[CRMService] {label} -> {len(all_items)} total record(s) "
            f"across {page} page(s) in {self._last_request_ms} ms"
        )
        return all_items

    def getCustomers(self):
        """Retrieve all customers from GET /get_customers (with pagination)."""
        Log.i("[CRMService] getCustomers() called")
        items = self._fetch_all_items("/get_customers", "customers")
        customers = []
        for row in items:
            customers.append(
                Customer(
                    id=row.get("id"),
                    customer_name=row.get("customer_name"),
                    category=row.get("category"),
                    category_description=row.get("category_description"),
                    geography_name=row.get("geography_name"),
                    type=row.get("type"),
                )
            )
        return customers

    def getContacts(self, id):
        """Retrieve contacts for customer id from GET /get_contacts/:id."""
        cust_id = str(id)
        Log.i(f"[CRMService] getContacts({cust_id}) called")
        items = self._fetch_all_items(f"/get_contacts/{cust_id}", "contacts")
        contacts = []
        for row in items:
            contacts.append(
                Contact(
                    id=row.get("id"),
                    name=row.get("name"),
                    title=row.get("title"),
                    company=row.get("company"),
                    phone=row.get("phone"),
                    contact_type=row.get("contact_type"),
                )
            )
        return contacts

    def getActivities(self, id):
        """Retrieve activities for customer id from GET /get_activities/:id."""
        cust_id = str(id)
        Log.i(f"[CRMService] getActivities({cust_id}) called")
        items = self._fetch_all_items(f"/get_activities/{cust_id}", "activities")
        activities = []
        for row in items:
            activities.append(
                Activity(
                    id=row.get("id"),
                    activity_type=row.get("activity_type"),
                    name=row.get("name"),
                    description=row.get("description"),
                    activity_date=row.get("activity_date"),
                    owner=row.get("owner"),
                    location=row.get("location"),
                )
            )
        return activities


if __name__ == "__main__":
    sample = '{"items":[{"id":128921367359463255259192874382471653779,"customer_name":"HapCor, Inc.","phone":null}]}'
    parsed = json.loads(_preserve_large_ids(sample))
    assert parsed["items"][0]["id"] == "128921367359463255259192874382471653779"
    Log.i("Testing complete - CRMService ID preservation verified")
