"""
color_utils.py
--------------
Extracts the dominant color from a product image URL using colorthief,
then fetches mathematically derived color harmonies from The Color API
(free, no API key required).

Usage:
    from color_utils import get_product_color_profile

    profile = get_product_color_profile("https://example.com/tshirt.jpg")
    print(profile)
    # {
    #     "dominant_rgb": [0, 71, 171],
    #     "dominant_hex": "#0047ab",
    #     "dominant_name": "cobalt",
    #     "harmonies": {
    #         "complement": ["rust", "burnt orange", "copper"],
    #         "analogic":   ["royal blue", "indigo", "steel blue"],
    #         "triad":      ["olive green", "mustard", "forest green"]
    #     },
    #     "all_harmonious_colors": ["rust", "burnt orange", "copper", "royal blue", ...]
    # }

Install dependencies:
    pip install colorthief httpx Pillow
"""

import io
import time
import logging
from typing import Optional

import httpx
from colorthief import ColorThief
from PIL import Image

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

COLOR_API_BASE = "https://www.thecolorapi.com"

# Harmony modes to fetch from The Color API
HARMONY_MODES = ["complement", "analogic", "triad"]

# Number of harmonious colors to fetch per mode
HARMONY_COUNT = 5

# Seconds to wait between Color API calls to avoid rate limiting
API_DELAY = 0.3

# HTTP timeout in seconds for image download and API calls
HTTP_TIMEOUT = 15

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Step 1: Download image and extract dominant RGB using colorthief
# ---------------------------------------------------------------------------

def extract_dominant_color(image_url: str) -> Optional[tuple[int, int, int]]:
    """
    Downloads the image at image_url and returns its dominant color as (R, G, B).
    Returns None if the image cannot be downloaded or processed.

    Args:
        image_url: Full URL to the product image (jpg, png, webp).

    Returns:
        A tuple (R, G, B) representing the dominant color, or None on failure.
    """
    if not image_url or not image_url.startswith("http"):
        logger.warning(f"Invalid image URL: {image_url}")
        return None

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = httpx.get(image_url, timeout=HTTP_TIMEOUT, headers=headers, follow_redirects=True)
        response.raise_for_status()

        # Load image bytes into PIL first to handle webp / unusual formats
        image = Image.open(io.BytesIO(response.content)).convert("RGB")

        # Save to in-memory buffer as JPEG for colorthief
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        buffer.seek(0)

        color_thief = ColorThief(buffer)
        dominant = color_thief.get_color(quality=1)  # returns (R, G, B)
        logger.info(f"Dominant color for {image_url}: RGB{dominant}")
        return dominant

    except httpx.HTTPStatusError as e:
        logger.warning(f"HTTP error downloading image {image_url}: {e}")
        return None
    except Exception as e:
        logger.warning(f"Failed to extract color from {image_url}: {e}")
        return None


# ---------------------------------------------------------------------------
# Step 2: Convert RGB to hex string
# ---------------------------------------------------------------------------

def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    Converts an (R, G, B) tuple to a lowercase hex string like '#0047ab'.

    Args:
        r: Red channel (0–255)
        g: Green channel (0–255)
        b: Blue channel (0–255)

    Returns:
        Hex color string e.g. '#0047ab'
    """
    return "#{:02x}{:02x}{:02x}".format(r, g, b)


# ---------------------------------------------------------------------------
# Step 3: Get color name from The Color API
# ---------------------------------------------------------------------------

def get_color_name(r: int, g: int, b: int) -> str:
    """
    Fetches the human-readable name for an RGB color from The Color API.
    Example: (0, 71, 171) → 'cobalt'

    Args:
        r, g, b: RGB channel values (0–255)

    Returns:
        Lowercase color name string, or 'unknown' on failure.
    """
    try:
        url = f"{COLOR_API_BASE}/id?rgb={r},{g},{b}"
        response = httpx.get(url, timeout=HTTP_TIMEOUT)
        response.raise_for_status()
        data = response.json()
        name = data.get("name", {}).get("value", "unknown").lower()
        logger.info(f"Color name for RGB({r},{g},{b}): {name}")
        return name
    except Exception as e:
        logger.warning(f"Failed to get color name for RGB({r},{g},{b}): {e}")
        return "unknown"


# ---------------------------------------------------------------------------
# Step 4: Fetch color harmonies from The Color API
# ---------------------------------------------------------------------------

def get_color_harmonies(r: int, g: int, b: int) -> dict[str, list[str]]:
    """
    Fetches complementary, analogic, and triadic harmonies for a given RGB
    color from The Color API. Returns a dict mapping harmony mode to a list
    of color name strings.

    Args:
        r, g, b: Dominant color RGB values.

    Returns:
        Dict like:
        {
            "complement": ["rust", "burnt orange", "copper"],
            "analogic":   ["royal blue", "indigo", "steel blue"],
            "triad":      ["olive green", "mustard", "forest green"]
        }
    """
    harmonies: dict[str, list[str]] = {}

    for mode in HARMONY_MODES:
        try:
            url = (
                f"{COLOR_API_BASE}/scheme"
                f"?rgb={r},{g},{b}"
                f"&mode={mode}"
                f"&count={HARMONY_COUNT}"
            )
            response = httpx.get(url, timeout=HTTP_TIMEOUT)
            response.raise_for_status()
            data = response.json()

            # Extract color names, skip empty/unknown
            color_names = []
            for color_obj in data.get("colors", []):
                name = color_obj.get("name", {}).get("value", "").strip().lower()
                if name and name != "unknown":
                    color_names.append(name)

            harmonies[mode] = color_names
            logger.info(f"Harmonies [{mode}] for RGB({r},{g},{b}): {color_names}")

            # Polite delay between API calls
            time.sleep(API_DELAY)

        except Exception as e:
            logger.warning(f"Failed to fetch [{mode}] harmonies for RGB({r},{g},{b}): {e}")
            harmonies[mode] = []

    return harmonies


# ---------------------------------------------------------------------------
# Step 5: Main public function — full color profile for a product image URL
# ---------------------------------------------------------------------------

def get_product_color_profile(image_url: str) -> dict:
    """
    Full pipeline: downloads the product image, extracts dominant color,
    fetches its human-readable name and all harmony combinations from
    The Color API.

    Args:
        image_url: URL of the product image to analyze.

    Returns:
        A dict with:
        - dominant_rgb (list[int]): [R, G, B]
        - dominant_hex (str): e.g. '#0047ab'
        - dominant_name (str): e.g. 'cobalt'
        - harmonies (dict): mode → list of color names
        - all_harmonious_colors (list[str]): flat deduplicated list of all
          harmonious color names — used for ChromaDB metadata storage

        Returns a fallback dict with empty values on failure.
    """
    fallback = {
        "dominant_rgb": [],
        "dominant_hex": "",
        "dominant_name": "unknown",
        "harmonies": {mode: [] for mode in HARMONY_MODES},
        "all_harmonious_colors": []
    }

    # Extract dominant color from image
    dominant = extract_dominant_color(image_url)
    if dominant is None:
        logger.warning(f"Could not extract color from: {image_url}")
        return fallback

    r, g, b = dominant
    hex_color = rgb_to_hex(r, g, b)

    # Get color name
    time.sleep(API_DELAY)
    color_name = get_color_name(r, g, b)

    # Get harmonies
    harmonies = get_color_harmonies(r, g, b)

    # Flatten all harmonious colors into one deduplicated list
    seen = set()
    all_harmonious = []
    for names in harmonies.values():
        for name in names:
            if name not in seen:
                seen.add(name)
                all_harmonious.append(name)

    return {
        "dominant_rgb": [r, g, b],
        "dominant_hex": hex_color,
        "dominant_name": color_name,
        "harmonies": harmonies,
        "all_harmonious_colors": all_harmonious
    }


# ---------------------------------------------------------------------------
# Step 6: Batch enrich a list of product dicts with color profile data
# ---------------------------------------------------------------------------

def enrich_products_with_color(products: list[dict]) -> list[dict]:
    """
    Takes a list of product dicts (each must have an 'image_url' key) and
    adds color profile fields to each product in-place.

    New fields added to each product:
        - dominant_hex (str)
        - dominant_name (str)
        - harmonies (dict)
        - all_harmonious_colors (list[str])

    Products with no image_url or failed color extraction keep their original
    'color' field and get empty harmony fields.

    Args:
        products: List of product dicts from the scraper.

    Returns:
        The same list with color profile fields added.
    """
    total = len(products)
    for i, product in enumerate(products):
        image_url = product.get("image_url", "")
        logger.info(f"[{i+1}/{total}] Enriching color for: {product.get('name', 'Unknown')}")

        profile = get_product_color_profile(image_url)

        # Override scraped 'color' field with actual extracted color name
        # only if extraction succeeded
        if profile["dominant_name"] != "unknown":
            product["color"] = profile["dominant_name"]

        product["dominant_hex"] = profile["dominant_hex"]
        product["harmonies"] = profile["harmonies"]
        product["all_harmonious_colors"] = profile["all_harmonious_colors"]

    return products


# ---------------------------------------------------------------------------
# Quick test — run directly to verify the pipeline works
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Test with a public image
    test_url = "https://static.zara.net/assets/public/test-image.jpg"

    # Use a reliable public test image if Zara URL doesn't work
    fallback_test_url = "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=400"

    print("Testing color_utils pipeline...")
    print("-" * 50)

    profile = get_product_color_profile(fallback_test_url)

    print(f"Dominant RGB  : {profile['dominant_rgb']}")
    print(f"Dominant Hex  : {profile['dominant_hex']}")
    print(f"Dominant Name : {profile['dominant_name']}")
    print(f"Complement    : {profile['harmonies'].get('complement', [])}")
    print(f"Analogic      : {profile['harmonies'].get('analogic', [])}")
    print(f"Triad         : {profile['harmonies'].get('triad', [])}")
    print(f"All harmonious: {profile['all_harmonious_colors']}")