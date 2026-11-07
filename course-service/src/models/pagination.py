from src.models.common import Schema


class Pagination(Schema):
    offset: int
    limit: int
    total: int


class Page[T](Schema):
    data: list[T]
    pagination: Pagination
