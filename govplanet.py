# -*- coding: utf-8 -*-

"""Extractor for GovPlanet.com"""

import re
from .common import Extractor, Message
from .. import text

try:
    from urllib.parse import parse_qs, unquote
except ImportError:
    from urlparse import parse_qs
    from urllib import unquote


class GovPlanetExtractor(Extractor):
    """Base class for GovPlanet extractors"""
    category = "govplanet"
    root = "https://www.govplanet.com"

    directory_fmt = ("{category}", "{search_title}", "{title}-{item_id}")
    filename_fmt = "{filename}.{extension}"
    archive_fmt = "{item_id}_{filename}"

    _title_re = re.compile(r'<meta property="og:title" content="([^"]+)"')
    _image_re = re.compile(r'"hrFilename":"(https?://[^"]+)"')
    _hr_suffix_re = re.compile(r'-hr(\.[^.]+)$')

    def _check_url(self, url):
        """Check if URL is accessible via HEAD request"""
        try:
            response = self.request(url, method="HEAD", fatal=False, notfound="ok")
            return response.status_code == 200
        except Exception:
            return False

    def _extract_item(self, url, search_title):
        """Extract images from a single item page"""
        html = self.request(url).text

        # Extract title from meta tag
        title_match = self._title_re.search(html)
        if title_match:
            title = title_match.group(1)
        else:
            title = url.rstrip("/").split("/")[-2].replace("-", " ")

        # Extract item ID from URL
        item_id = url.rstrip("/").split("/")[-1]

        # Build base data dict
        data = {
            "item_id": item_id,
            "title": title,
            "search_title": search_title,
        }

        # Yield directory
        yield Message.Directory, "", data

        # Extract high-res images
        seen = set()
        for img_url in self._image_re.findall(html):
            clean_url = img_url.split("?")[0]

            if clean_url in seen:
                continue
            seen.add(clean_url)

            # Generate non-hr URL by removing -hr suffix
            base_url = self._hr_suffix_re.sub(r'\1', clean_url)

            # Determine which URL to use
            if base_url != clean_url:
                # Check if hr version is accessible
                if self._check_url(clean_url):
                    # Use hr version
                    self.log.debug("Using HR: %s", clean_url)
                    img_data = text.nameext_from_url(clean_url, data.copy())
                    yield Message.Url, clean_url, img_data
                else:
                    # Use non-hr version
                    self.log.debug("HR unavailable, using: %s", base_url)
                    img_data = text.nameext_from_url(base_url, data.copy())
                    yield Message.Url, base_url, img_data
            else:
                # No hr suffix, just use as-is
                img_data = text.nameext_from_url(clean_url, data.copy())
                yield Message.Url, clean_url, img_data


class GovPlanetItemExtractor(GovPlanetExtractor):
    """Extractor for individual GovPlanet listings"""
    subcategory = "item"

    pattern = r"(?:https?://)?(?:www\.)?govplanet\.com/for-sale/([^/?#]+)/(\d+)"
    example = "https://www.govplanet.com/for-sale/Listing-Title/123456"

    def __init__(self, match):
        GovPlanetExtractor.__init__(self, match)
        self.item_slug = match.group(1)
        self.item_id = match.group(2)

    def items(self):
        url = "{}/for-sale/{}/{}".format(self.root, self.item_slug, self.item_id)
        yield from self._extract_item(url, "Uncategorized")


class GovPlanetSearchExtractor(GovPlanetExtractor):
    """Extractor for GovPlanet search results"""
    subcategory = "search"

    pattern = r"(?:https?://)?(?:www\.)?govplanet\.com/jsp/s/search\.ips\?([^#]+)"
    example = "https://www.govplanet.com/jsp/s/search.ips?c=2767"

    _item_link_re = re.compile(r'href="(/for-sale/[^"]+/(\d+))[^"]*"')
    _search_title_re = re.compile(r"<h1[^>]*>\s*#?\s*([^<]+)</h1>", re.IGNORECASE)

    # Query parameter reference:
    #
    # tc      = truck category
    # m       = make
    # md      = model
    # l2      = location
    # ms      = marketplace
    # c       = type (sub category)
    # fp      = buying type (buy now / auction)
    # ica     = ironclad insurance
    # k       = keyword
    # q       = query
    # ct      = category
    # mf      = unknown
    # sm      = unknown (sm=1 redirects to login)
    # mode    = unknown
    # groupId = unknown (lot number?)
    # h       = unknown
    # msg     = auction group (multiple items from featured auction)
    # kwtag   = unknown (motd, navbar)
    #
    # yr (year ranges):
    #   1900 = before 2000
    #   2000 = 2000 - 2009
    #   2010 = 2010 - 2014
    #   2015 = 2015 - 2019
    #   2020 = 2020 - 2024
    #   2025 = 2025 - 2029
    #
    # p_us (price in USD):
    #   -1      = any price
    #   0       = $0 - $999
    #   1000    = $1,000 - $4,999
    #   5000    = $5,000 - $9,999
    #   10000   = $10,000 - $49,999
    #   50000   = $50,000 - $99,999
    #   100000  = $100,000 - $499,999
    #   500000  = $500,000 - $999,999
    #   1000000 = $1,000,000+
    #
    # p_can (price in CAD):
    #   -1      = any price
    #   0       = $0 - $999
    #   1000    = $1,000 - $4,999
    #   5000    = $5,000 - $9,999
    #   10000   = $10,000 - $49,999
    #   50000   = $50,000 - $99,999
    #   100000  = $100,000 - $499,999
    #   500000  = $500,000 - $999,999
    #   1000000 = $1,000,000+
    #
    # p_eu (price in EUR):
    #   -1      = any price
    #   0       = 0 - 999
    #   1000    = 1,000 - 4,999
    #   5000    = 5,000 - 9,999
    #   10000   = 10,000 - 49,999
    #   50000   = 50,000 - 99,999
    #   100000  = 100,000 - 499,999
    #   500000  = 500,000 - 999,999
    #   1000000 = 1,000,000+
    #
    # p_gpb (price in GBP):
    #   -1      = any price
    #   0       = 0 - 999
    #   1000    = 1,000 - 4,999
    #   5000    = 5,000 - 9,999
    #   10000   = 10,000 - 49,999
    #   50000   = 50,000 - 99,999
    #   100000  = 100,000 - 499,999
    #   500000  = 500,000 - 999,999
    #   1000000 = 1,000,000+

    # Year range lookup
    _year_ranges = {
        "1900": "Pre-2000 model year",
        "2000": "2000-2009 model year",
        "2010": "2010-2014 model year",
        "2015": "2015-2019 model year",
        "2020": "2020-2024 model year",
        "2025": "2025-2029 model year",
    }

    # USD price range lookup
    _price_usd = {
        "-1": "Any Price USD",
        "0": "$0-$999 USD",
        "1000": "$1,000-$4,999 USD",
        "5000": "$5,000-$9,999 USD",
        "10000": "$10,000-$49,999 USD",
        "50000": "$50,000-$99,999 USD",
        "100000": "$100,000-$499,999 USD",
        "500000": "$500,000-$999,999 USD",
        "1000000": "$1,000,000+ USD",
    }

    # CAD price range lookup
    _price_cad = {
        "-1": "Any Price CAD",
        "0": "$0-$999 CAD",
        "1000": "$1,000-$4,999 CAD",
        "5000": "$5,000-$9,999 CAD",
        "10000": "$10,000-$49,999 CAD",
        "50000": "$50,000-$99,999 CAD",
        "100000": "$100,000-$499,999 CAD",
        "500000": "$500,000-$999,999 CAD",
        "1000000": "$1,000,000+ CAD",
    }

    # EUR price range lookup
    _price_eur = {
        "-1": "Any Price EUR",
        "0": "0-999 EUR",
        "1000": "1,000-4,999 EUR",
        "5000": "5,000-9,999 EUR",
        "10000": "10,000-49,999 EUR",
        "50000": "50,000-99,999 EUR",
        "100000": "100,000-499,999 EUR",
        "500000": "500,000-999,999 EUR",
        "1000000": "1,000,000+ EUR",
    }

    # GBP price range lookup
    _price_gbp = {
        "-1": "Any Price GBP",
        "0": "0-999 GBP",
        "1000": "1,000-4,999 GBP",
        "5000": "5,000-9,999 GBP",
        "10000": "10,000-49,999 GBP",
        "50000": "50,000-99,999 GBP",
        "100000": "100,000-499,999 GBP",
        "500000": "500,000-999,999 GBP",
        "1000000": "1,000,000+ GBP",
    }

    # Parameters to use for building folder name (in priority order)
    _name_params = ("m", "md", "q", "k", "tc", "ct", "c", "yr", "p_us", "p_can", "p_eu", "p_gpb", "l2", "msg")

    # Parameters to skip (not useful for folder naming)
    _skip_params = ("sm", "mode", "h", "mf", "kwtag", "ica", "fp", "ms")

    def __init__(self, match):
        GovPlanetExtractor.__init__(self, match)
        self.query = match.group(1)

    def _translate_param(self, key, value):
        """Translate parameter value to human-readable string"""
        value = value.strip()

        if key == "yr":
            return self._year_ranges.get(value, value)
        elif key == "p_us":
            return self._price_usd.get(value, value)
        elif key == "p_can":
            return self._price_cad.get(value, value)
        elif key == "p_eu":
            return self._price_eur.get(value, value)
        elif key == "p_gpb":
            return self._price_gbp.get(value, value)
        else:
            # Return decoded value for text parameters
            return unquote(value).replace("+", " ").strip()

    def _search_title_from_query(self):
        """Build a search title from URL query parameters"""
        params = parse_qs(self.query)

        parts = []

        # First pass: prioritized parameters
        for key in self._name_params:
            if key in params:
                value = params[key][0]
                translated = self._translate_param(key, value)
                if translated:
                    parts.append(translated)

        if parts:
            return " ".join(parts)

        # Fallback: use any non-skipped parameter
        for key, values in params.items():
            if key not in self._skip_params:
                translated = self._translate_param(key, values[0])
                if translated:
                    parts.append(translated)

        if parts:
            return " ".join(parts)

        return "Search"

    def items(self):
        url = "{}/jsp/s/search.ips?{}".format(self.root, self.query)
        html = self.request(url).text

        self.log.debug("Page length: %d", len(html))

        # Extract search title from H1
        search_title = None
        title_match = self._search_title_re.search(html)
        if title_match:
            raw_title = title_match.group(1).strip()
            search_title = re.sub(r"^Used\s+", "", raw_title)
            search_title = re.sub(r"\s+for sale$", "", search_title, flags=re.IGNORECASE)
            search_title = search_title.strip()

        # Fallback to query parameters if H1 not found or generic
        if not search_title or search_title.lower() == "search":
            search_title = self._search_title_from_query()

        self.log.debug("Search title: %s", search_title)

        # Find all item links
        matches = self._item_link_re.findall(html)
        self.log.debug("Found %d raw matches", len(matches))

        # Deduplicate by item ID
        seen_ids = set()
        unique_links = []
        for link, item_id in matches:
            if item_id not in seen_ids:
                seen_ids.add(item_id)
                clean_link = link.split("?")[0]
                unique_links.append(clean_link)

        self.log.debug("Found %d unique item links", len(unique_links))

        # Inline extraction - fetch each item page and extract images
        for rel_link in unique_links:
            abs_url = self.root + rel_link
            self.log.debug("Extracting: %s", abs_url)
            yield from self._extract_item(abs_url, search_title)
