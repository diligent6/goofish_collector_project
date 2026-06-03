from typing import Optional

from sqlalchemy.orm import Session

from backend.models.link import ShopLink


class ShopLinkDAO:
    @staticmethod
    def get_all(session: Session) -> list[ShopLink]:
        return session.query(ShopLink).order_by(ShopLink.created_at.desc()).all()

    @staticmethod
    def get_by_id(session: Session, link_id: str) -> Optional[ShopLink]:
        return session.query(ShopLink).filter(ShopLink.id == link_id).first()

    @staticmethod
    def get_by_url(session: Session, url: str) -> Optional[ShopLink]:
        return session.query(ShopLink).filter(ShopLink.url == url).first()

    @staticmethod
    def find_by_url(session: Session, url: str) -> Optional[ShopLink]:
        return session.query(ShopLink).filter(ShopLink.url == url).first()

    @staticmethod
    def create(session: Session, link: ShopLink, commit: bool = True) -> ShopLink:
        session.add(link)
        if commit:
            session.commit()
            session.refresh(link)
        else:
            session.flush()
        return link

    @staticmethod
    def delete(session: Session, link_id: str) -> bool:
        """删除采集链接，返回是否找到并删除。"""
        link = session.query(ShopLink).filter(ShopLink.id == link_id).first()
        if not link:
            return False
        session.delete(link)
        session.commit()
        return True

    @staticmethod
    def update_status(session: Session, link_id: str, status: str, last_run_at: Optional[str] = None) -> None:
        link = session.query(ShopLink).filter(ShopLink.id == link_id).first()
        if not link:
            return
        link.last_status = status
        if last_run_at:
            link.last_run_at = last_run_at
        session.commit()
