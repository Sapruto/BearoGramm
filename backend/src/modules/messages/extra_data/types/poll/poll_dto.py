from typing import List

from pydantic import BaseModel


class VoteRequest(BaseModel):
    option_indexes: List[int]


class VoteResponse(BaseModel):
    results: List[int]
    total_voters: int
    my_vote: List[int]
