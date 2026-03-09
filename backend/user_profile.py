from sqlalchemy.orm import Session

from backend.models import UserPreference


def get_user_preferences(db: Session, user_id: int) -> dict[str, str]:
    records = db.query(UserPreference).filter(UserPreference.user_id == user_id).all()
    return {item.preference_key: item.preference_value for item in records}


def upsert_user_preferences(
    db: Session, user_id: int, preferences: dict[str, str]
) -> dict[str, str]:
    for key, value in preferences.items():
        record = (
            db.query(UserPreference)
            .filter(
                UserPreference.user_id == user_id,
                UserPreference.preference_key == key,
            )
            .first()
        )
        if record:
            record.preference_value = value
        else:
            db.add(
                UserPreference(
                    user_id=user_id,
                    preference_key=key,
                    preference_value=value,
                )
            )

    db.commit()
    return get_user_preferences(db, user_id)
