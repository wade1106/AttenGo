"""Unit tests for Haversine geofence calculations."""
import pytest
from unittest.mock import MagicMock

from app.utils.geofence import (
    haversine_distance,
    check_location_validity,
    format_coordinates,
    get_distance_text,
)


class TestHaversineDistance:
    """Tests for Haversine distance calculation."""

    def test_same_location_is_zero(self):
        distance = haversine_distance(25.0330, 121.5654, 25.0330, 121.5654)
        assert distance == pytest.approx(0.0, abs=0.001)

    def test_known_distance_taipei_to_taichung(self):
        """Distance from Taipei 101 to Taichung station is ~150 km."""
        lat1, lng1 = 25.0330, 121.5654  # Taipei 101
        lat2, lng2 = 24.1367, 120.6843  # Taichung station
        distance = haversine_distance(lat1, lng1, lat2, lng2)
        assert 145_000 < distance < 160_000

    def test_short_distance_within_same_building(self):
        """Two points ~100 meters apart."""
        lat1, lng1 = 25.0330, 121.5654
        # Move approximately 90 meters north (~0.0009 degrees latitude)
        lat2, lng2 = 25.0339, 121.5654
        distance = haversine_distance(lat1, lng1, lat2, lng2)
        assert 80 < distance < 110

    def test_symmetry(self):
        """Distance A→B should equal B→A."""
        lat1, lng1 = 25.0330, 121.5654
        lat2, lng2 = 25.0400, 121.5700
        d1 = haversine_distance(lat1, lng1, lat2, lng2)
        d2 = haversine_distance(lat2, lng2, lat1, lng1)
        assert d1 == pytest.approx(d2, rel=1e-9)

    def test_equator_crossing(self):
        """Points across the equator."""
        d = haversine_distance(1.0, 103.8, -1.0, 103.8)
        assert d == pytest.approx(222_390, rel=0.01)

    def test_antimeridian_crossing(self):
        """Points across the antimeridian (±180 longitude)."""
        d = haversine_distance(0.0, 179.9, 0.0, -179.9)
        assert d == pytest.approx(22_239, rel=0.05)

    def test_north_pole_to_equator(self):
        """Quarter of Earth's circumference ≈ 10_000 km."""
        d = haversine_distance(90.0, 0.0, 0.0, 0.0)
        assert d == pytest.approx(10_007_543, rel=0.01)


class TestCheckLocationValidity:
    """Tests for check_location_validity."""

    def _make_location(self, lat, lng, radius_meters, user_id=None):
        loc = MagicMock()
        loc.lat = lat
        loc.lng = lng
        loc.radius_meters = radius_meters
        loc.user_id = user_id
        return loc

    def test_user_inside_radius(self):
        locations = [self._make_location(25.0330, 121.5654, 200)]
        # ~90 meters away
        is_valid, matched = check_location_validity(25.0338, 121.5654, locations)
        assert is_valid is True
        assert matched is not None

    def test_user_outside_radius(self):
        locations = [self._make_location(25.0330, 121.5654, 50)]
        # ~90 meters away, outside 50m radius
        is_valid, matched = check_location_validity(25.0338, 121.5654, locations)
        assert is_valid is False
        assert matched is None

    def test_no_locations_returns_false(self):
        is_valid, matched = check_location_validity(25.0330, 121.5654, [])
        assert is_valid is False
        assert matched is None

    def test_multiple_locations_first_match_wins(self):
        loc1 = self._make_location(25.0330, 121.5654, 50)   # too small
        loc2 = self._make_location(25.0330, 121.5654, 200)  # large enough
        is_valid, matched = check_location_validity(25.0338, 121.5654, [loc1, loc2])
        assert is_valid is True
        assert matched is loc2

    def test_exactly_on_boundary(self):
        """A point exactly at radius_meters should be valid (<=)."""
        # 100 meters north of reference point
        lat_offset = 100 / 111_320  # ~0.000899 degrees
        locations = [self._make_location(25.0330, 121.5654, 100)]
        user_lat = 25.0330 + lat_offset
        is_valid, _ = check_location_validity(user_lat, 121.5654, locations)
        assert is_valid is True


class TestHelpers:
    """Tests for helper functions."""

    def test_format_coordinates(self):
        result = format_coordinates(25.033000, 121.565400)
        assert result == "25.033000, 121.565400"

    def test_get_distance_text_meters(self):
        assert get_distance_text(500) == "500 公尺"

    def test_get_distance_text_kilometers(self):
        result = get_distance_text(1500)
        assert "公里" in result
        assert "1.50" in result

    def test_get_distance_text_exactly_one_km(self):
        result = get_distance_text(1000)
        assert "公里" in result