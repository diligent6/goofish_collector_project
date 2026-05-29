from sqlalchemy.orm import Session

from dao.group_dao import ShopGroupDAO, ShopGroupAssignDAO
from services.analysis_service import invalidate_cache


def get_groups(session: Session) -> dict:
    groups = ShopGroupDAO.get_all(session)
    assigns = ShopGroupAssignDAO.get_assignments(session)
    return {
        "groups": [{"id": str(g.id), "name": g.name} for g in groups],
        "assignments": {k: str(v) for k, v in assigns.items()},
    }


def _resolve_default_group_id(session: Session) -> int:
    default = ShopGroupDAO.get_by_name(session, "未分组")
    if default:
        return default.id
    return ShopGroupDAO.create(session, "未分组").id


def save_groups(session: Session, config: dict) -> dict:
    incoming_groups = config.get("groups", []) or []
    incoming_assigns = config.get("assignments", {}) or {}

    # Map: incoming id (string, may be temp like "g_1234") -> real DB int id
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

        # Temp id (e.g. "g_1234") or stale id — create or reuse by name
        existing_by_name = ShopGroupDAO.get_by_name(session, name)
        if existing_by_name:
            real_id = existing_by_name.id
        else:
            real_id = ShopGroupDAO.create(session, name).id
        id_map[raw_id] = real_id
        incoming_real_ids.add(real_id)

    # Delete any DB groups no longer present (except 未分组)
    default_id = _resolve_default_group_id(session)
    incoming_real_ids.add(default_id)
    for existing in ShopGroupDAO.get_all(session):
        if existing.id not in incoming_real_ids and existing.name != "未分组":
            ShopGroupAssignDAO.reassign_group(session, existing.id, default_id)
            ShopGroupDAO.delete(session, existing.id)

    # Apply assignments — translate incoming ids through id_map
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
