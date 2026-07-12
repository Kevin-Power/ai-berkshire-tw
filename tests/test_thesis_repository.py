from datetime import datetime
from zoneinfo import ZoneInfo

from guwenguanzhi.domain.models import ThesisCreate, ThesisEventCreate, ThesisStatus
from guwenguanzhi.storage import Database, ThesisRepository


def test_material_invalidation_changes_thesis_status() -> None:
    database = Database("sqlite:///:memory:")
    database.create_schema()
    repository = ThesisRepository(database)
    thesis = repository.create(
        ThesisCreate(
            symbol="2330",
            title="測試投資論點",
            thesis_text="這是一段足夠長度且可驗證的投資論點。",
        )
    )

    updated = repository.add_event(
        thesis.thesis_id,
        ThesisEventCreate(
            event_type="invalidation",
            summary="核心假設已被新事實推翻。",
            source_url="https://example.com/source",
            observed_at=datetime(2026, 7, 13, 9, tzinfo=ZoneInfo("Asia/Taipei")),
            material=True,
        ),
    )

    assert updated is not None
    assert updated.status == ThesisStatus.INVALIDATED
    assert len(updated.events) == 1
    assert repository.get("missing") is None
    database.engine.dispose()
