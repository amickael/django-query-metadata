from typing import TypedDict


class TraceInfo(TypedDict):
    filename: str
    line_no: int
    function: str
