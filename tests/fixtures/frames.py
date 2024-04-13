import copy
from typing import Optional

__all__ = [
    "DEEP_TRACE",
    "SHALLOW_TRACE",
]


class MockCode:
    def __init__(self, code_path: str, line_no: int, func: str):
        self.co_filename = code_path
        self.co_firstlineno = line_no
        self.co_name = func


class MockFrame:
    def __init__(self, code_path: str, line_no: int, func: str):
        self.f_back: Optional["MockFrame"] = None
        self.f_code = MockCode(code_path, line_no, func)

    def build_stack(self, stack: list["MockFrame"]):
        _frame = self
        for _next_frame in stack:
            _frame.f_back = _next_frame
            _frame = _next_frame
        return self


_MOCK_CURRENT_FRAME = MockFrame(
    "/.venv/lib/python/site-packages/django_query_metadata/transformer.py",
    106,
    "__call__",
)

SHALLOW_FRAME_STACK = [
    MockFrame(
        "/src/middleware/request_middleware.py",
        50,
        "process_request",
    ),
    MockFrame(
        "/src/apps/polls/views.py",
        63,
        "get",
    ),
    MockFrame(
        "/.venv/lib/python/site-packages/django/db/models/query.py",
        305,
        "execute_sql",
    ),
    MockFrame(
        "/.venv/lib/python/site-packages/django/db/models/sql.py",
        261,
        "prepare_statement",
    ),
    MockFrame(
        "/src/apps/polls/models.py",
        156,
        "get_users",
    ),
]

DEEP_FRAME_STACK = [
    MockFrame(
        "/src/middleware/request_middleware.py",
        50,
        "process_request",
    ),
    MockFrame(
        "/src/apps/polls/views.py",
        63,
        "get",
    ),
    MockFrame(
        "/.venv/lib/python/site-packages/django/db/models/query.py",
        305,
        "execute_sql",
    ),
    MockFrame(
        "/.venv/lib/python/site-packages/django/db/models/sql.py",
        261,
        "prepare_statement",
    ),
    MockFrame(
        "/.venv/lib/python/site-packages/django-plugin/instrumentation.py",
        136,
        "instrument",
    ),
    MockFrame(
        "/src/apps/polls/models.py",
        156,
        "get_users",
    ),
    MockFrame(
        "/src/apps/polls/tasks.py",
        124,
        "task",
    ),
]

DEEP_TRACE = copy.deepcopy(_MOCK_CURRENT_FRAME).build_stack(DEEP_FRAME_STACK)
SHALLOW_TRACE = copy.deepcopy(_MOCK_CURRENT_FRAME).build_stack(SHALLOW_FRAME_STACK)
