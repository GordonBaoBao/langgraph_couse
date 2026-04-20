from contextlib import contextmanager
from typing import Any, Iterator, List, Optional, Tuple

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    WRITES_IDX_MAP,
    get_checkpoint_id, PendingWrite,
)

#pip install pymysql dbutils
import pymysql
from dbutils.pooled_db import PooledDB


class MySQLSaver(BaseCheckpointSaver):

    def __init__(self, pool: PooledDB):
        super().__init__()
        self.pool = pool

    @classmethod
    @contextmanager
    def from_conn_string(cls, conn_string: str) -> Iterator["MySQLSaver"]:
        params = dict(pair.split("=") for pair in conn_string.split(";"))
        pool = PooledDB(
            pymysql,
            maxconnections=10,
            host=params["host"],
            port=int(params.get("port", 3306)),
            user=params["user"],
            password=params["password"],
            database=params["db"],
            cursorclass=pymysql.cursors.DictCursor,
        )
        yield MySQLSaver(pool)

    def _get_conn(self):
        return self.pool.connection()

    def setup(self):
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS checkpoints (
                        thread_id VARCHAR(128) NOT NULL,
                        checkpoint_ns VARCHAR(128) NOT NULL DEFAULT '',
                        checkpoint_id VARCHAR(128) NOT NULL,
                        parent_checkpoint_id VARCHAR(128) DEFAULT '',
                        type VARCHAR(100),
                        checkpoint LONGBLOB,
                        metadata_type VARCHAR(100),
                        metadata LONGBLOB,
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
                    )
                """)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS checkpoint_writes (
                        thread_id VARCHAR(128) NOT NULL,
                        checkpoint_ns VARCHAR(128) NOT NULL DEFAULT '',
                        checkpoint_id VARCHAR(128) NOT NULL,
                        task_id VARCHAR(128) NOT NULL,
                        idx INTEGER NOT NULL,
                        channel VARCHAR(128),
                        type VARCHAR(100),
                        value LONGBLOB,
                        PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id, task_id, idx)
                    )
                """)
                conn.commit()
        finally:
            conn.close()

    def put(self, config: RunnableConfig, checkpoint: Checkpoint,
            metadata: CheckpointMetadata, new_versions: ChannelVersions) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = checkpoint["id"]
        parent_checkpoint_id = config["configurable"].get("checkpoint_id", "")
        type_, serialized_checkpoint = self.serde.dumps_typed(checkpoint)
        metadata_type, serialized_metadata = self.serde.dumps_typed(metadata)
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    """INSERT INTO checkpoints (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id, type, checkpoint, metadata_type, metadata)
                       VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                       ON DUPLICATE KEY UPDATE type=%s, checkpoint=%s, metadata_type=%s, metadata=%s, parent_checkpoint_id=%s""",
                    (thread_id, checkpoint_ns, checkpoint_id, parent_checkpoint_id,
                     type_, serialized_checkpoint, metadata_type, serialized_metadata,
                     type_, serialized_checkpoint, metadata_type, serialized_metadata, parent_checkpoint_id),
                )
                conn.commit()
        finally:
            conn.close()
        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }

    def put_writes(self, config: RunnableConfig, writes: List[Tuple[str, Any]], task_id: str) -> None:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        checkpoint_id = config["configurable"]["checkpoint_id"]
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                for idx, (channel, value) in enumerate(writes):
                    idx_ = WRITES_IDX_MAP.get(channel, idx)
                    type_, serialized_value = self.serde.dumps_typed(value)
                    if all(w[0] in WRITES_IDX_MAP for w in writes):
                        cursor.execute(
                            """INSERT INTO checkpoint_writes (thread_id, checkpoint_ns, checkpoint_id, task_id, idx, channel, type, value)
                               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                               ON DUPLICATE KEY UPDATE channel=%s, type=%s, value=%s""",
                            (thread_id, checkpoint_ns, checkpoint_id, task_id, idx_, channel, type_, serialized_value,
                             channel, type_, serialized_value),
                        )
                    else:
                        cursor.execute(
                            """INSERT IGNORE INTO checkpoint_writes (thread_id, checkpoint_ns, checkpoint_id, task_id, idx, channel, type, value)
                               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                            (thread_id, checkpoint_ns, checkpoint_id, task_id, idx_, channel, type_, serialized_value),
                        )
                conn.commit()
        finally:
            conn.close()

    def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_id = get_checkpoint_id(config)
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                if checkpoint_id:
                    cursor.execute(
                        "SELECT * FROM checkpoints WHERE thread_id=%s AND checkpoint_ns=%s AND checkpoint_id=%s",
                        (thread_id, checkpoint_ns, checkpoint_id),
                    )
                else:
                    cursor.execute(
                        "SELECT * FROM checkpoints WHERE thread_id=%s AND checkpoint_ns=%s ORDER BY checkpoint_id DESC LIMIT 1",
                        (thread_id, checkpoint_ns),
                    )
                row = cursor.fetchone()
        finally:
            conn.close()
        if not row:
            return None
        checkpoint_id = row["checkpoint_id"]
        parent_checkpoint_id = row["parent_checkpoint_id"]
        checkpoint = self.serde.loads_typed((row["type"], row["checkpoint"]))
        metadata = self.serde.loads_typed((row["metadata_type"], row["metadata"]))
        pending_writes = self._load_pending_writes(thread_id, checkpoint_ns, checkpoint_id)
        config_out = {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }
        parent_config = None
        if parent_checkpoint_id:
            parent_config = {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_ns": checkpoint_ns,
                    "checkpoint_id": parent_checkpoint_id,
                }
            }
        return CheckpointTuple(
            config=config_out,
            checkpoint=checkpoint,
            metadata=metadata,
            parent_config=parent_config,
            pending_writes=pending_writes,
        )

    def list(self, config: Optional[RunnableConfig], *, filter=None,
             before: Optional[RunnableConfig] = None, limit: Optional[int] = None) -> Iterator[CheckpointTuple]:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        query = "SELECT * FROM checkpoints WHERE thread_id=%s AND checkpoint_ns=%s"
        params = [thread_id, checkpoint_ns]
        if before:
            query += " AND checkpoint_id < %s"
            params.append(before["configurable"]["checkpoint_id"])
        query += " ORDER BY checkpoint_id DESC"
        if limit:
            query += " LIMIT %s"
            params.append(limit)
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
        finally:
            conn.close()
        for row in rows:
            cid = row["checkpoint_id"]
            checkpoint = self.serde.loads_typed((row["type"], row["checkpoint"]))
            metadata = self.serde.loads_typed((row["metadata_type"], row["metadata"]))
            parent_checkpoint_id = row["parent_checkpoint_id"]
            pending_writes = self._load_pending_writes(thread_id, checkpoint_ns, cid)
            config_out = {"configurable": {"thread_id": thread_id, "checkpoint_ns": checkpoint_ns, "checkpoint_id": cid}}
            parent_config = None
            if parent_checkpoint_id:
                parent_config = {"configurable": {"thread_id": thread_id, "checkpoint_ns": checkpoint_ns, "checkpoint_id": parent_checkpoint_id}}
            yield CheckpointTuple(config=config_out, checkpoint=checkpoint, metadata=metadata, parent_config=parent_config, pending_writes=pending_writes)

    def _load_pending_writes(self, thread_id, checkpoint_ns, checkpoint_id) -> List[PendingWrite]:
        conn = self._get_conn()
        try:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT task_id, idx, channel, type, value FROM checkpoint_writes WHERE thread_id=%s AND checkpoint_ns=%s AND checkpoint_id=%s ORDER BY task_id, idx",
                    (thread_id, checkpoint_ns, checkpoint_id),
                )
                rows = cursor.fetchall()
        finally:
            conn.close()
        writes = []
        for row in rows:
            value = self.serde.loads_typed((row["type"], row["value"]))
            writes.append((row["task_id"], row["channel"], value))
        return writes
