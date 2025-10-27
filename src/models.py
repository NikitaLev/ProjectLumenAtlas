# Датаклассы модели: Node и Edge

from dataclasses import dataclass
from typing import Optional
import time
import uuid

def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

@dataclass
class Node:
    id: str
    title: str
    body: str
    x: float
    y: float
    z: float
    image_path: Optional[str] = None
    tags: str = ""
    created_at: str = ""
    updated_at: str = ""

    @staticmethod
    def new(title="New node", body="", x=0.0, y=0.0, z=0.0, image_path=None, tags=""):
        now = now_iso()
        return Node(id=str(uuid.uuid4()), title=title, body=body, x=x, y=y, z=z,
                    image_path=image_path, tags=tags, created_at=now, updated_at=now)

@dataclass
class Edge:
    id: str
    source: str
    target: str
    label: str = ""
    weight: float = 1.0

    @staticmethod
    def new(source, target, label=""):
        return Edge(id=str(uuid.uuid4()), source=source, target=target, label=label, weight=1.0)
