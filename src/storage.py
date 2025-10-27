# Простая обёртка SQLite для Node/Edge CRUD

import sqlite3
from typing import List, Optional
from models import Node, Edge
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "graph.db")

class Storage:
    def __init__(self, path=None):
        self.path = path or DB_PATH
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self._init_schema()

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id TEXT PRIMARY KEY,
            title TEXT,
            body TEXT,
            x REAL,
            y REAL,
            z REAL,
            image_path TEXT,
            tags TEXT,
            created_at TEXT,
            updated_at TEXT
        )""")
        cur.execute("""
        CREATE TABLE IF NOT EXISTS edges (
            id TEXT PRIMARY KEY,
            source TEXT,
            target TEXT,
            label TEXT,
            weight REAL
        )""")
        self.conn.commit()

    # Node CRUD
    def add_node(self, node: Node):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO nodes VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (node.id, node.title, node.body, node.x, node.y, node.z,
                     node.image_path, node.tags, node.created_at, node.updated_at))
        self.conn.commit()

    def update_node(self, node: Node):
        cur = self.conn.cursor()
        cur.execute("""UPDATE nodes SET title=?, body=?, x=?, y=?, z=?, image_path=?, tags=?, updated_at=?
                       WHERE id=?""",
                    (node.title, node.body, node.x, node.y, node.z,
                     node.image_path, node.tags, node.updated_at, node.id))
        self.conn.commit()

    def delete_node(self, node_id: str):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM nodes WHERE id=?", (node_id,))
        cur.execute("DELETE FROM edges WHERE source=? OR target=?", (node_id, node_id))
        self.conn.commit()

    def all_nodes(self) -> List[Node]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM nodes")
        rows = cur.fetchall()
        return [Node(*r) for r in rows]

    def get_node(self, node_id: str) -> Optional[Node]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM nodes WHERE id=?", (node_id,))
        r = cur.fetchone()
        return Node(*r) if r else None

    # Edge CRUD
    def add_edge(self, edge: Edge):
        cur = self.conn.cursor()
        cur.execute("INSERT INTO edges VALUES (?,?,?,?,?)",
                    (edge.id, edge.source, edge.target, edge.label, edge.weight))
        self.conn.commit()

    def update_edge(self, edge: Edge):
        cur = self.conn.cursor()
        cur.execute("UPDATE edges SET source=?, target=?, label=?, weight=? WHERE id=?",
                    (edge.source, edge.target, edge.label, edge.weight, edge.id))
        self.conn.commit()

    def delete_edge(self, edge_id: str):
        cur = self.conn.cursor()
        cur.execute("DELETE FROM edges WHERE id=?", (edge_id,))
        self.conn.commit()

    def all_edges(self) -> List[Edge]:
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM edges")
        rows = cur.fetchall()
        return [Edge(*r) for r in rows]
