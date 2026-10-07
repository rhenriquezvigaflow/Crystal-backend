from __future__ import annotations

from pathlib import Path
import sys

from sqlalchemy import func

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.db.session import SessionLocal
from app.models.country import Country
from app.models.lagoon import Lagoon
from app.models.role import ProductType


LAGOON_ID = "vida_lagoon"


def upsert() -> None:
    db = SessionLocal()
    try:
        country = db.query(Country).filter(func.lower(Country.name) == "argentina").one_or_none()
        if country is None:
            raise RuntimeError("Country Argentina was not found.")

        lagoon = db.get(Lagoon, LAGOON_ID)
        values = {
            "name": "Vida Lagoon",
            "plc_type": "Rockwell",
            "country_id": country.id,
            "timezone": "America/Buenos_Aires",
            "ip": "192.168.15.10",
            "enable": True,
            "scada_layout": "layout7",
            "product_type": ProductType.CRYSTAL,
        }
        if lagoon is None:
            db.add(Lagoon(id=LAGOON_ID, **values))
        else:
            for field, value in values.items():
                setattr(lagoon, field, value)

        db.commit()
        print(f"{LAGOON_ID} is enabled for product crystal with layout7.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    upsert()
