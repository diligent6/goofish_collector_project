from schemas.base import CamelModel


class GroupInfo(CamelModel):
    id: str
    name: str


class GroupConfig(CamelModel):
    groups: list[GroupInfo] = []
    assignments: dict[str, str] = {}


class SaveGroupsRequest(CamelModel):
    groups: list[GroupInfo] = []
    assignments: dict[str, str] = {}
