from typing import Optional

from sqlalchemy.orm import Session

from backend.models.link import ItemLink


class ItemLinkDAO:
    @staticmethod
    def get_all(session: Session) -> list[ItemLink]:
        return session.query(ItemLink).order_by(ItemLink.created_at.desc()).all()

    @staticmethod
    def get_by_id(session: Session, link_id: str) -> Optional[ItemLink]:
        return session.query(ItemLink).filter(ItemLink.id == link_id).first()

    @staticmethod
    def find_by_url(session: Session, url: str) -> Optional[ItemLink]:
        return session.query(ItemLink).filter(ItemLink.url == url).first()

    @staticmethod
    def create(session: Session, link: ItemLink, commit: bool = True) -> ItemLink:
        session.add(link)
        if commit:
            session.commit()
            session.refresh(link)
        else:
            session.flush()
        return link

    @staticmethod
    def update_status(session: Session, link_id: str, status: str, commit: bool = True) -> None:
        link = session.query(ItemLink).filter(ItemLink.id == link_id).first()
        if not link:
            return
        link.last_status = status
        if commit:
            session.commit()
