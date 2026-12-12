import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Any, Protocol, TypeVar

Document = dict[str, Any]
T = TypeVar("T")


class Transaction(Protocol):
    def get(self, path: str) -> Document | None: ...
    def list(self, collection: str) -> list[Document]: ...
    def put(self, path: str, value: Document) -> None: ...


class Store(Protocol):
    def exists(self, path: str) -> bool: ...
    def run(self, operation: Callable[[Transaction], T], *, write: bool = True) -> T: ...


class SQLiteTransaction:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get(self, path: str) -> Document | None:
        row = self.connection.execute("SELECT body FROM documents WHERE path = ?", (path,)).fetchone()
        return json.loads(row[0]) if row else None

    def list(self, collection: str) -> list[Document]:
        rows = self.connection.execute(
            "SELECT body FROM documents WHERE collection = ? ORDER BY path", (collection,)
        )
        return [json.loads(row[0]) for row in rows]

    def put(self, path: str, value: Document) -> None:
        self.connection.execute(
            """
            INSERT INTO documents (path, collection, body) VALUES (?, ?, ?)
            ON CONFLICT(path) DO UPDATE SET body = excluded.body
            """,
            (path, path.rsplit("/", 1)[0], json.dumps(value)),
        )


class SQLiteStore:
    """Persistent local development store with the same transaction contract as Firestore."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=10)) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    path TEXT PRIMARY KEY,
                    collection TEXT NOT NULL,
                    body TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS documents_collection ON documents(collection);
                """
            )

    def exists(self, path: str) -> bool:
        with closing(sqlite3.connect(self.path, timeout=10)) as connection:
            return connection.execute("SELECT 1 FROM documents WHERE path = ?", (path,)).fetchone() is not None

    def run(self, operation: Callable[[Transaction], T], *, write: bool = True) -> T:
        with closing(sqlite3.connect(self.path, timeout=10)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            return operation(SQLiteTransaction(connection))


class FirestoreTransaction:
    def __init__(self, client: Any, transaction: Any):
        self.client = client
        self.transaction = transaction
        self.pending: dict[str, Document] = {}

    def get(self, path: str) -> Document | None:
        if path in self.pending:
            return self.pending[path]
        snapshot = self.client.document(path).get(transaction=self.transaction)
        return snapshot.to_dict() if snapshot.exists else None

    def list(self, collection: str) -> list[Document]:
        documents = {
            snapshot.reference.path: snapshot.to_dict()
            for snapshot in self.client.collection(collection).stream(transaction=self.transaction)
        }
        documents.update(
            (path, value)
            for path, value in self.pending.items()
            if path.rsplit("/", 1)[0] == collection
        )
        return list(documents.values())

    def put(self, path: str, value: Document) -> None:
        self.pending[path] = value

    def flush(self) -> None:
        # Firestore requires every database read to precede the first write.
        for path, value in self.pending.items():
            self.transaction.set(self.client.document(path), value)


class FirestoreStore:
    def __init__(self, project: str | None, service_account_json: str | None):
        from google.cloud import firestore
        from google.oauth2 import service_account

        credentials = (
            service_account.Credentials.from_service_account_info(json.loads(service_account_json))
            if service_account_json
            else None
        )
        self.client = firestore.Client(project=project, credentials=credentials)
        self.transactional = firestore.transactional

    def exists(self, path: str) -> bool:
        return self.client.document(path).get().exists

    def run(self, operation: Callable[[Transaction], T], *, write: bool = True) -> T:
        @self.transactional
        def wrapped(raw_transaction):
            transaction = FirestoreTransaction(self.client, raw_transaction)
            result = operation(transaction)
            transaction.flush()
            return result

        return wrapped(self.client.transaction(read_only=not write))
