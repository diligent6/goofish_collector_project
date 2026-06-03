"""
共享数据库模块 — SQLite schema + DAO。

采集器和后端都导入此模块，避免反向依赖。
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

DATABASE_PATH = Path(__file__).resolve().parent.parent / "database" / "goofish.db"


def init_db(db_path: Optional[Path] = None) -> None:
    """初始化数据库表结构。"""
    path = db_path or DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(path)
    try:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shops (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_key TEXT UNIQUE NOT NULL,
                shop_identity TEXT,
                shop_url TEXT,
                shop_name TEXT,
                shop_name_customized INTEGER DEFAULT 0,
                created_at TEXT,
                updated_at TEXT,
                last_scan_at TEXT,
                last_scan_status TEXT,
                snapshot_count INTEGER DEFAULT 0,
                item_count INTEGER DEFAULT 0,
                on_sale_count INTEGER DEFAULT 0,
                scan_limit INTEGER DEFAULT NULL,
                UNIQUE(shop_key)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT UNIQUE NOT NULL,
                item_key TEXT,
                item_url TEXT,
                title TEXT,
                want_count INTEGER DEFAULT 0,
                view_count INTEGER DEFAULT 0,
                UNIQUE(item_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_id TEXT UNIQUE,
                shop_key TEXT NOT NULL,
                captured_at TEXT NOT NULL,
                scan_status TEXT DEFAULT 'completed',
                status_message TEXT,
                scan_limit TEXT,
                detail_interval INTEGER DEFAULT 0,
                item_count INTEGER DEFAULT 0,
                FOREIGN KEY (shop_key) REFERENCES shops(shop_key),
                UNIQUE(snapshot_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS item_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                snapshot_id INTEGER NOT NULL,
                captured_at TEXT NOT NULL,
                want_count INTEGER DEFAULT 0,
                view_count INTEGER DEFAULT 0,
                want_delta INTEGER DEFAULT 0,
                view_delta INTEGER DEFAULT 0,
                FOREIGN KEY (item_id) REFERENCES items(item_id),
                FOREIGN KEY (snapshot_id) REFERENCES snapshots(id),
                UNIQUE(item_id, snapshot_id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shop_groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS shop_group_assign (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop_key TEXT NOT NULL,
                group_id INTEGER NOT NULL,
                FOREIGN KEY (shop_key) REFERENCES shops(shop_key),
                FOREIGN KEY (group_id) REFERENCES shop_groups(id),
                UNIQUE(shop_key, group_id)
            )
        ''')

        _migrate_shop_groups(conn)
        
        conn.commit()
    finally:
        conn.close()


def _migrate_shop_groups(conn: sqlite3.Connection) -> None:
    """迁移旧的 shop_groups 数据（处理 TEXT 主键到 INTEGER 的迁移）。"""
    cursor = conn.cursor()
    
    cursor.execute("PRAGMA table_info(shop_groups)")
    columns = [col[1] for col in cursor.fetchall()]
    
    if 'group_id' in columns and 'id' not in columns:
        cursor.execute('SELECT * FROM shop_groups')
        old_groups = cursor.fetchall()
        
        cursor.execute('CREATE TABLE shop_groups_new (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL)')
        for row in old_groups:
            cursor.execute('INSERT INTO shop_groups_new (name) VALUES (?)', (row[1],))
        
        cursor.execute('SELECT * FROM shop_group_assign')
        old_assigns = cursor.fetchall()
        
        cursor.execute('CREATE TABLE shop_group_assign_new (id INTEGER PRIMARY KEY AUTOINCREMENT, shop_key TEXT NOT NULL, group_id INTEGER NOT NULL, UNIQUE(shop_key, group_id))')
        
        for row in old_assigns:
            cursor.execute('SELECT id FROM shop_groups_new WHERE name = ?', (row[1],))
            new_group = cursor.fetchone()
            if new_group:
                cursor.execute('INSERT INTO shop_group_assign_new (shop_key, group_id) VALUES (?, ?)', (row[0], new_group[0]))
        
        cursor.execute('DROP TABLE shop_group_assign')
        cursor.execute('ALTER TABLE shop_group_assign_new RENAME TO shop_group_assign')
        cursor.execute('DROP TABLE shop_groups')
        cursor.execute('ALTER TABLE shop_groups_new RENAME TO shop_groups')


def get_db(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """获取数据库连接。"""
    path = db_path or DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


class ShopDB:
    @staticmethod
    def create_or_update(conn: sqlite3.Connection, data: dict) -> dict:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO shops 
            (shop_key, shop_identity, shop_url, shop_name, shop_name_customized,
             created_at, updated_at, last_scan_at, last_scan_status, snapshot_count, 
             item_count, on_sale_count, scan_limit)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('shopKey'),
            data.get('shopIdentity'),
            data.get('shopUrl'),
            data.get('shopName'),
            data.get('shopNameCustomized', False),
            data.get('createdAt'),
            data.get('updatedAt'),
            data.get('lastScanAt'),
            data.get('lastScanStatus'),
            data.get('snapshotCount', 0),
            data.get('itemCount', 0),
            data.get('onSaleCount', 0),
            data.get('scanLimit'),
        ))
        return {'id': cursor.lastrowid, **data}

    @staticmethod
    def get_all(conn: sqlite3.Connection) -> list[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shops ORDER BY shop_name')
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_by_key(conn: sqlite3.Connection, shop_key: str) -> Optional[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shops WHERE shop_key = ?', (shop_key,))
        row = cursor.fetchone()
        return dict(row) if row else None


class ItemDB:
    @staticmethod
    def create_or_update(conn: sqlite3.Connection, data: dict) -> dict:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO items 
            (item_id, item_key, item_url, title, want_count, view_count)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data.get('itemId'),
            data.get('itemKey'),
            data.get('itemUrl'),
            data.get('title'),
            data.get('wantCount', 0),
            data.get('viewCount', 0),
        ))
        return {'id': cursor.lastrowid, **data}

    @staticmethod
    def get_all(conn: sqlite3.Connection) -> list[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM items ORDER BY title')
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, item_id: str) -> Optional[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM items WHERE item_id = ?', (item_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


class SnapshotDB:
    @staticmethod
    def create_or_update(conn: sqlite3.Connection, data: dict) -> dict:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO snapshots 
            (snapshot_id, shop_key, captured_at, scan_status, status_message, 
             scan_limit, detail_interval, item_count, on_sale_count, task_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('snapshotId'),
            data.get('shopKey'),
            data.get('capturedAt'),
            data.get('scanStatus', 'completed'),
            data.get('statusMessage'),
            data.get('scanLimit'),
            data.get('detailInterval', 0),
            data.get('itemCount', 0),
            data.get('onSaleCount', 0),
            data.get('taskId'),
        ))
        return {'id': cursor.lastrowid, **data}

    @staticmethod
    def get_by_shop(conn: sqlite3.Connection, shop_key: str) -> list[dict]:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM snapshots WHERE shop_key = ? ORDER BY captured_at',
            (shop_key,)
        )
        return [dict(row) for row in cursor.fetchall()]


class ItemRecordDB:
    @staticmethod
    def create_or_update(conn: sqlite3.Connection, data: dict) -> dict:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO item_records 
            (item_id, snapshot_id, captured_at, want_count, view_count, want_delta, view_delta)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('itemId'),
            data.get('snapshotId'),
            data.get('capturedAt'),
            data.get('wantCount', 0),
            data.get('viewCount', 0),
            data.get('wantDelta', 0),
            data.get('viewDelta', 0),
        ))
        return {'id': cursor.lastrowid, **data}


class ShopGroupDB:
    @staticmethod
    def create_or_update(conn: sqlite3.Connection, data: dict) -> dict:
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO shop_groups (name) VALUES (?)', (data.get('name'),))
        return {'id': cursor.lastrowid, 'name': data.get('name')}

    @staticmethod
    def get_all(conn: sqlite3.Connection) -> list[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shop_groups ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def delete(conn: sqlite3.Connection, group_id: int) -> None:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM shop_group_assign WHERE group_id = ?', (group_id,))
        cursor.execute('DELETE FROM shop_groups WHERE id = ?', (group_id,))
        conn.commit()


class ShopGroupAssignDB:
    @staticmethod
    def assign(conn: sqlite3.Connection, shop_key: str, group_id: int) -> None:
        cursor = conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO shop_group_assign (shop_key, group_id) VALUES (?, ?)',
                      (shop_key, group_id))

    @staticmethod
    def get_by_group(conn: sqlite3.Connection, group_id: int) -> list[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shop_group_assign WHERE group_id = ?', (group_id,))
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_by_shop(conn: sqlite3.Connection, shop_key: str) -> Optional[dict]:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM shop_group_assign WHERE shop_key = ?', (shop_key,))
        row = cursor.fetchone()
        return dict(row) if row else None

    @staticmethod
    def remove(conn: sqlite3.Connection, shop_key: str) -> None:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM shop_group_assign WHERE shop_key = ?', (shop_key,))