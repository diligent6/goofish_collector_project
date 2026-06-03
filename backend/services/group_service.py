from sqlalchemy.orm import Session

from backend.dao.group_dao import ShopGroupDAO, ShopGroupAssignDAO
from backend.dao.item_group_dao import ItemGroupDAO, ItemGroupAssignDAO
from backend.services.analysis_service import invalidate_cache


def get_groups(session: Session) -> dict:
    groups = ShopGroupDAO.get_all(session)
    assigns = ShopGroupAssignDAO.get_assignments(session)
    return {
        "groups": [{"id": str(g.id), "name": g.name} for g in groups],
        "assignments": {k: str(v) for k, v in assigns.items()},
    }


def save_groups(session: Session, config: dict) -> dict:
    incoming_groups = config.get("groups", []) or []
    incoming_assigns = config.get("assignments", {}) or {}

    id_map: dict[str, int] = {}
    incoming_real_ids: set[int] = set()

    for group in incoming_groups:
        raw_id = str(group.get("id", "")).strip()
        name = (group.get("name") or "").strip()
        if not name:
            continue

        if raw_id.isdigit():
            existing = ShopGroupDAO.get_by_id(session, int(raw_id))
            if existing:
                if existing.name != name:
                    ShopGroupDAO.update(session, existing.id, name)
                id_map[raw_id] = existing.id
                incoming_real_ids.add(existing.id)
                continue

        existing_by_name = ShopGroupDAO.get_by_name(session, name)
        if existing_by_name:
            real_id = existing_by_name.id
        else:
            real_id = ShopGroupDAO.create(session, name).id
        id_map[raw_id] = real_id
        incoming_real_ids.add(real_id)

    for existing in ShopGroupDAO.get_all(session):
        if existing.id not in incoming_real_ids:
            ShopGroupAssignDAO.delete_by_group(session, existing.id)
            ShopGroupDAO.delete(session, existing.id)

    current_assigns = ShopGroupAssignDAO.get_assignments(session)
    for shop_key in current_assigns:
        if shop_key not in incoming_assigns:
            ShopGroupAssignDAO.assign(session, shop_key, None)

    for shop_key, raw_gid in incoming_assigns.items():
        raw_gid = str(raw_gid)
        if raw_gid in id_map:
            ShopGroupAssignDAO.assign(session, shop_key, id_map[raw_gid])
        elif raw_gid.isdigit():
            gid_int = int(raw_gid)
            if ShopGroupDAO.get_by_id(session, gid_int):
                ShopGroupAssignDAO.assign(session, shop_key, gid_int)

    invalidate_cache()
    return get_groups(session)


# ---------- Item groups ----------

def get_item_groups(session: Session) -> dict:
    groups = ItemGroupDAO.get_all(session)
    assigns = ItemGroupAssignDAO.get_assignments(session)
    return {
        "groups": [{"id": str(g.id), "name": g.name} for g in groups],
        "assignments": {k: str(v) for k, v in assigns.items()},
    }


def save_item_groups(session: Session, config: dict) -> dict:
    incoming_groups = config.get("groups", []) or []
    incoming_assigns = config.get("assignments", {}) or {}

    id_map: dict[str, int] = {}
    incoming_real_ids: set[int] = set()

    for group in incoming_groups:
        raw_id = str(group.get("id", "")).strip()
        name = (group.get("name") or "").strip()
        if not name:
            continue
        if raw_id.isdigit():
            existing = ItemGroupDAO.get_by_id(session, int(raw_id))
            if existing:
                if existing.name != name:
                    ItemGroupDAO.update(session, existing.id, name)
                id_map[raw_id] = existing.id
                incoming_real_ids.add(existing.id)
                continue
        existing_by_name = ItemGroupDAO.get_by_name(session, name)
        if existing_by_name:
            real_id = existing_by_name.id
        else:
            real_id = ItemGroupDAO.create(session, name).id
        id_map[raw_id] = real_id
        incoming_real_ids.add(real_id)

    for existing in ItemGroupDAO.get_all(session):
        if existing.id not in incoming_real_ids:
            ItemGroupAssignDAO.delete_by_group(session, existing.id)
            ItemGroupDAO.delete(session, existing.id)

    for item_id, raw_gid in incoming_assigns.items():
        raw_gid = str(raw_gid)
        if raw_gid in id_map:
            ItemGroupAssignDAO.assign(session, item_id, id_map[raw_gid])
        elif raw_gid.isdigit():
            gid_int = int(raw_gid)
            if ItemGroupDAO.get_by_id(session, gid_int):
                ItemGroupAssignDAO.assign(session, item_id, gid_int)

    return get_item_groups(session)
