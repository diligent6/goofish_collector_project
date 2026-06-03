from sqlalchemy.orm import Session

from backend.models.app_setting import AppSetting


class AppSettingDAO:
    @staticmethod
    def get(session: Session, key: str) -> str | None:
        row = session.query(AppSetting).filter(AppSetting.key == key).first()
        return row.value if row else None

    @staticmethod
    def set(session: Session, key: str, value: str) -> None:
        row = session.query(AppSetting).filter(AppSetting.key == key).first()
        if row:
            row.value = value
        else:
            row = AppSetting(key=key, value=value)
            session.add(row)
        session.commit()
