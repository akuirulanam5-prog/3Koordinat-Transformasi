"""QELHORA — Three Celestial Coordinate Systems. One Universe.

Celestial Coordinate Transformation & Visualization (Python 3.10 Native Desktop Edition).
"""

from kbs.app_meta import (
    BUILD_DATE,
    BUILD_NUMBER,
    DESCRIPTION,
    PRODUCT_NAME,
    RELEASE_CHANNEL,
    TAGLINE,
    VERSION,
)

__version__ = VERSION
__app_name__ = PRODUCT_NAME
__tagline__ = TAGLINE
__description__ = DESCRIPTION
__edition__ = f"{PRODUCT_NAME} v{VERSION} ({RELEASE_CHANNEL}, Build {BUILD_NUMBER}, {BUILD_DATE})"
