"""Country name -> ISO-3166 alpha-2 (e.g. 'United States' -> 'US')."""
from __future__ import annotations

from typing import Optional

_NAME_TO_ISO = {
    "united states": "US", "united states of america": "US", "usa": "US",
    "u.s.": "US", "u.s.a.": "US", "america": "US",
    "united kingdom": "GB", "uk": "GB", "england": "GB",
    "great britain": "GB", "britain": "GB",
    "india": "IN", "canada": "CA", "germany": "DE", "france": "FR",
    "australia": "AU", "netherlands": "NL", "ireland": "IE",
    "singapore": "SG", "spain": "ES", "italy": "IT", "brazil": "BR",
    "japan": "JP", "china": "CN", "mexico": "MX", "poland": "PL",
    "sweden": "SE", "switzerland": "CH",
}


def to_iso_country(raw) -> Optional[str]:
    if not raw:
        return None
    s = str(raw).strip()
    if len(s) == 2 and s.isalpha():
        return s.upper()

    key = s.lower().strip(". ")
    if key in _NAME_TO_ISO:
        return _NAME_TO_ISO[key]

    try:  # optional richer lookup
        import pycountry  # type: ignore

        return pycountry.countries.lookup(s).alpha_2
    except Exception:
        return None
