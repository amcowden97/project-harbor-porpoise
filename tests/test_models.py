from datetime import datetime

import pytest
from pydantic import ValidationError

from app.models import Vessel


def test_canonical_vessel_schema() -> None:
    vessel = Vessel(
        mmsi="367123456",
        name="WASHINGTON FERRY",
        latitude=47.565,
        longitude=-122.626,
        speed_knots=12.4,
        course_degrees=180,
        vessel_type="passenger",
        observed_at="2026-07-30T16:00:00Z",
    )

    assert vessel.observed_at == datetime.fromisoformat("2026-07-30T16:00:00+00:00")


def test_vessel_rejects_source_specific_fields() -> None:
    with pytest.raises(ValidationError):
        Vessel(
            mmsi="367123456",
            name="WASHINGTON FERRY",
            latitude=47.565,
            longitude=-122.626,
            speed_knots=12.4,
            course_degrees=180,
            vessel_type="passenger",
            observed_at="2026-07-30T16:00:00Z",
            source_payload={"unexpected": True},
        )

