"""Geofence utilities for attendance location validation."""
import math
from decimal import Decimal
from typing import List, Optional, Tuple

from app.models.attendance import AttendanceLocation


def haversine_distance(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float
) -> float:
    """Calculate the great-circle distance between two points on Earth using Haversine formula.

    Args:
        lat1: Latitude of point 1 (degrees)
        lng1: Longitude of point 1 (degrees)
        lat2: Latitude of point 2 (degrees)
        lng2: Longitude of point 2 (degrees)

    Returns:
        Distance in meters
    """
    # Earth radius in meters
    R = 6_371_000

    # Convert to radians
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lng = math.radians(lng2 - lng1)

    # Haversine formula
    a = (
        math.sin(delta_lat / 2) ** 2 +
        math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def check_location_validity(
    user_lat: float,
    user_lng: float,
    locations: List[AttendanceLocation]
) -> Tuple[bool, Optional[AttendanceLocation]]:
    """Check if user's location is within any of the allowed locations.

    Args:
        user_lat: User's latitude
        user_lng: User's longitude
        locations: List of allowed attendance locations

    Returns:
        Tuple of (is_valid, matched_location or None)
    """
    for location in locations:
        distance = haversine_distance(
            user_lat,
            user_lng,
            float(location.lat),
            float(location.lng)
        )

        if distance <= float(location.radius_meters):
            return True, location

    return False, None


def format_coordinates(lat: float, lng: float) -> str:
    """Format coordinates for display."""
    return f"{lat:.6f}, {lng:.6f}"


def get_distance_text(distance_meters: float) -> str:
    """Get human-readable distance text."""
    if distance_meters < 1000:
        return f"{distance_meters:.0f} 公尺"
    else:
        return f"{distance_meters / 1000:.2f} 公里"
