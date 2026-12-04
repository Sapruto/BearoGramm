from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Self, Tuple, Union
from pydantic import Field, field_validator

from ..interfaces.query_interface import QueryInterface
from ...types_var import Fields


class FilterOp(str, Enum):
    EQ = "="
    NE = "!="
    GT = ">"
    GTE = ">="
    LT = "<"
    LTE = "<="
    IN = "in"
    NOT_IN = "not_in"
    LIKE = "like"
    ILIKE = "ilike"
    IS_NULL = "is_null"


FilterValue = Union[Any, Tuple[Union[FilterOp, str], Any]]


class SqlQuery(QueryInterface):
    filters: Optional[Dict[Fields, FilterValue]] = None
    limit: Optional[int] = Field(
        None, ge=1, description="Maximum number of records to return"
    )
    offset: Optional[int] = Field(None, ge=0, description="Number of records to skip")
    order_by: Optional[List[Tuple[Fields, Literal["asc", "desc"]]]] = Field(
        None, description="List of (field, direction) tuples for sorting"
    )

    @field_validator("order_by", mode="before")
    @classmethod
    def validate_order_by(cls, v: Any) -> Any:
        if not v:
            return v
        return [(field, direction.lower()) for field, direction in v]

    def add_filter(
        self, field: Fields, value: Any, op: Optional[Union[FilterOp, str]] = None
    ) -> Self:
        if self.filters is None:
            self.filters = {}
        self.filters[field] = (op, value) if op is not None else value
        return self

    def remove_filter(self, field: Fields) -> Self:
        if self.filters and field in self.filters:
            del self.filters[field]
        return self

    def add_order_by(self, field: Fields, direction: str = "asc") -> Self:
        if self.order_by is None:
            self.order_by = []
        direction_lower = direction.lower()
        if direction_lower not in {"asc", "desc"}:
            raise ValueError(f"Direction must be 'asc' or 'desc', got '{direction}'")
        self.order_by.append((field, direction_lower))  # type: ignore[arg-type]
        return self

    def clear_order_by(self) -> Self:
        self.order_by = None
        return self

    def clear_filters(self) -> Self:
        self.filters = None
        return self

    def reset(self) -> Self:
        self.filters = None
        self.limit = None
        self.offset = None
        self.order_by = None
        return self
