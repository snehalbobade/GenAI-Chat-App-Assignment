from dataclasses import dataclass
from datetime import datetime


@dataclass
class Session:
    session_id: int
    session_user: str
    created_at: datetime


@dataclass
class Message:
    role: str
    content: str
