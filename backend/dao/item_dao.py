from sqlalchemy.orm import Session

from models.item import Item


class ItemDAO:
    @staticmethod
    def get_by_id(session: Session, item_id: str) -> Item | None:
        return session.query(Item).filter(Item.item_id == item_id).first()

    @staticmethod
    def create_or_update(session: Session, data: dict) -> Item:
        item = session.query(Item).filter(Item.item_id == data["itemId"]).first()
        if item:
            item.item_key = data.get("itemKey")
            item.item_url = data.get("itemUrl")
            item.title = data.get("title")
            item.want_count = data.get("wantCount", 0)
            item.view_count = data.get("viewCount", 0)
        else:
            item = Item(
                item_id=data["itemId"],
                item_key=data.get("itemKey"),
                item_url=data.get("itemUrl"),
                title=data.get("title"),
                want_count=data.get("wantCount", 0),
                view_count=data.get("viewCount", 0),
            )
            session.add(item)
        session.commit()
        session.refresh(item)
        return item
