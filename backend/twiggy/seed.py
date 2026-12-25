import json

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from twiggy.config import get_settings
from twiggy.db import get_engine
from twiggy.models import Dish, Restaurant


def seed(session: Session) -> None:
    """Load the dataset, overwriting rows that already exist."""
    data_dir = get_settings().data_dir
    for model, filename in ((Restaurant, "restaurants.json"), (Dish, "dishes.json")):
        rows = json.loads((data_dir / filename).read_text())
        statement = insert(model)
        updates = {
            column.name: statement.excluded[column.name]
            for column in model.__table__.columns
            if not column.primary_key
        }
        session.execute(statement.on_conflict_do_update(index_elements=["id"], set_=updates), rows)


if __name__ == "__main__":
    with Session(get_engine()) as session, session.begin():
        seed(session)
