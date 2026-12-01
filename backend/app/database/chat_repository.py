"""SQLite persistence for chatbot conversations and message turns."""

from datetime import datetime, timezone
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
import uuid

from backend.app.errors import ArticleDatabaseError, ArticleNotFound, ChatDatabaseError, ConversationNotFound, DocumentDatabaseError, DocumentNotFound


def _timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ChatRepository:
    def __init__(self, database_path):
        self.database_path = str(database_path)

    def _connect(self):
        path = Path(self.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        try:
            with self._connection() as connection:
                connection.executescript("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                        role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_messages_conversation
                        ON messages(conversation_id, id);
                    CREATE TABLE IF NOT EXISTS articles (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        topic TEXT NOT NULL,
                        language TEXT NOT NULL CHECK (language IN ('English', 'German')),
                        style TEXT NOT NULL,
                        length TEXT NOT NULL,
                        audience TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS idx_articles_created_at
                        ON articles(created_at DESC, id DESC);
                    CREATE TABLE IF NOT EXISTS documents (
                        id TEXT PRIMARY KEY,
                        filename TEXT NOT NULL,
                        storage_key TEXT NOT NULL UNIQUE,
                        content_hash TEXT,
                        file_size INTEGER NOT NULL,
                        page_count INTEGER NOT NULL,
                        uploaded_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS document_pages (
                        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                        page_number INTEGER NOT NULL,
                        extracted_text TEXT NOT NULL,
                        PRIMARY KEY (document_id, page_number)
                    );
                    CREATE TABLE IF NOT EXISTS document_chunks (
                        id TEXT PRIMARY KEY,
                        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                        chunk_index INTEGER NOT NULL,
                        page_number INTEGER NOT NULL,
                        start_index INTEGER,
                        chunk_text TEXT NOT NULL,
                        metadata_json TEXT NOT NULL,
                        UNIQUE (document_id, chunk_index)
                    );
                    CREATE INDEX IF NOT EXISTS idx_document_chunks_document
                        ON document_chunks(document_id, chunk_index);
                """)
                document_columns = {
                    row["name"] for row in connection.execute("PRAGMA table_info(documents)").fetchall()
                }
                if "content_hash" not in document_columns:
                    connection.execute("ALTER TABLE documents ADD COLUMN content_hash TEXT")
                connection.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS idx_documents_content_hash "
                    "ON documents(content_hash) WHERE content_hash IS NOT NULL"
                )
        except (OSError, sqlite3.Error) as exc:
            raise ChatDatabaseError("Chat history database could not be initialized.") from exc

    def save_turn(self, conversation_id, user_text, assistant_text):
        now = _timestamp()
        try:
            with self._connection() as connection:
                connection.execute("BEGIN IMMEDIATE")
                if conversation_id is None:
                    conversation_id = str(uuid.uuid4())
                    title = user_text.strip().replace("\r", " ").replace("\n", " ")[:80] or "New conversation"
                    connection.execute(
                        "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                        (conversation_id, title, now, now),
                    )
                elif not connection.execute("SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)).fetchone():
                    raise ConversationNotFound("Conversation not found.")
                connection.executemany(
                    "INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                    ((conversation_id, "user", user_text, now), (conversation_id, "assistant", assistant_text, now)),
                )
                connection.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))
                connection.commit()
                return conversation_id
        except ConversationNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise ChatDatabaseError("Chat turn could not be saved to the history database.") from exc

    def list_conversations(self):
        try:
            with self._connection() as connection:
                rows = connection.execute("""
                    SELECT c.id, c.title, c.created_at, c.updated_at, COUNT(m.id) AS message_count
                    FROM conversations AS c
                    LEFT JOIN messages AS m ON m.conversation_id = c.id
                    GROUP BY c.id
                    ORDER BY c.updated_at DESC, c.id DESC
                """).fetchall()
                return [dict(row) for row in rows]
        except (OSError, sqlite3.Error) as exc:
            raise ChatDatabaseError("Chat history could not be loaded from the database.") from exc

    def get_conversation(self, conversation_id):
        try:
            with self._connection() as connection:
                conversation = connection.execute(
                    "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
                    (conversation_id,),
                ).fetchone()
                if conversation is None:
                    raise ConversationNotFound("Conversation not found.")
                messages = connection.execute(
                    "SELECT id, role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
                    (conversation_id,),
                ).fetchall()
                result = dict(conversation)
                result["messages"] = [dict(message) for message in messages]
                return result
        except ConversationNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise ChatDatabaseError("Conversation could not be loaded from the database.") from exc

    def delete_conversation(self, conversation_id):
        try:
            with self._connection() as connection:
                cursor = connection.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
                if cursor.rowcount == 0:
                    raise ConversationNotFound("Conversation not found.")
        except ConversationNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise ChatDatabaseError("Conversation could not be deleted from the database.") from exc

    def find_document_by_hash(self, content_hash):
        try:
            with self._connection() as connection:
                row = connection.execute(
                    "SELECT id, filename, file_size, page_count, uploaded_at FROM documents WHERE content_hash = ?",
                    (content_hash,),
                ).fetchone()
                if row is None:
                    return None
                document = dict(row)
                document["chunk_count"] = connection.execute(
                    "SELECT COUNT(*) FROM document_chunks WHERE document_id = ?", (document["id"],)
                ).fetchone()[0]
                return document
        except (OSError, sqlite3.Error) as exc:
            raise DocumentDatabaseError("Duplicate document check failed in the local database.") from exc

    def save_document(self, document_id, filename, storage_key, content_hash, file_size, pages, chunks):
        uploaded_at = _timestamp()
        try:
            with self._connection() as connection:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute(
                    "INSERT INTO documents (id, filename, storage_key, content_hash, file_size, page_count, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (document_id, filename, storage_key, content_hash, file_size, len(pages), uploaded_at),
                )
                connection.executemany(
                    "INSERT INTO document_pages (document_id, page_number, extracted_text) VALUES (?, ?, ?)",
                    ((document_id, page["page_number"], page["text"]) for page in pages),
                )
                connection.executemany(
                    "INSERT INTO document_chunks (id, document_id, chunk_index, page_number, start_index, chunk_text, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ((
                        str(uuid.uuid4()), document_id, chunk["chunk_index"], chunk["page_number"],
                        chunk["start_index"], chunk["text"], json.dumps(chunk["metadata"], ensure_ascii=False),
                    ) for chunk in chunks),
                )
                connection.commit()
                return document_id, uploaded_at
        except (OSError, sqlite3.Error) as exc:
            raise DocumentDatabaseError("Document metadata could not be saved to the local database.") from exc

    def delete_document(self, document_id):
        try:
            with self._connection() as connection:
                cursor = connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
                if cursor.rowcount == 0:
                    raise DocumentNotFound("Document not found.")
        except DocumentNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DocumentDatabaseError("Document metadata could not be deleted from the local database.") from exc

    def save_document_chunks(self, document_id, chunks):
        try:
            with self._connection() as connection:
                if not connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone():
                    raise DocumentNotFound("Document not found.")
                connection.execute("DELETE FROM document_chunks WHERE document_id = ?", (document_id,))
                connection.executemany(
                    "INSERT INTO document_chunks (id, document_id, chunk_index, page_number, start_index, chunk_text, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ((
                        str(uuid.uuid4()), document_id, chunk["chunk_index"], chunk["page_number"],
                        chunk["start_index"], chunk["text"], json.dumps(chunk["metadata"], ensure_ascii=False),
                    ) for chunk in chunks),
                )
        except DocumentNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise DocumentDatabaseError("Document chunks could not be saved to the local database.") from exc

    def list_documents(self):
        try:
            with self._connection() as connection:
                rows = connection.execute(
                    """SELECT d.id, d.filename, d.file_size, d.page_count, d.uploaded_at,
                              COUNT(c.id) AS chunk_count
                       FROM documents AS d
                       LEFT JOIN document_chunks AS c ON c.document_id = d.id
                       GROUP BY d.id
                       ORDER BY d.uploaded_at DESC, d.id DESC"""
                ).fetchall()
                return [dict(row) for row in rows]
        except (OSError, sqlite3.Error) as exc:
            raise DocumentDatabaseError("Saved documents could not be loaded from the local database.") from exc

    def get_document(self, document_id):
        try:
            with self._connection() as connection:
                document = connection.execute(
                    "SELECT id, filename, storage_key, content_hash, file_size, page_count, uploaded_at FROM documents WHERE id = ?",
                    (document_id,),
                ).fetchone()
                if document is None:
                    raise DocumentNotFound("Document not found.")
                pages = connection.execute(
                    "SELECT page_number, extracted_text FROM document_pages WHERE document_id = ? ORDER BY page_number",
                    (document_id,),
                ).fetchall()
                chunks = connection.execute(
                    "SELECT id, chunk_index, page_number, start_index, chunk_text, metadata_json FROM document_chunks WHERE document_id = ? ORDER BY chunk_index",
                    (document_id,),
                ).fetchall()
                result = dict(document)
                result["pages"] = [dict(page) for page in pages]
                result["chunks"] = [{
                    "id": chunk["id"],
                    "chunk_index": chunk["chunk_index"],
                    "page_number": chunk["page_number"],
                    "start_index": chunk["start_index"],
                    "text": chunk["chunk_text"],
                    "metadata": json.loads(chunk["metadata_json"]),
                } for chunk in chunks]
                return result
        except DocumentNotFound:
            raise
        except (OSError, sqlite3.Error, json.JSONDecodeError) as exc:
            raise DocumentDatabaseError("Document could not be retrieved from the local database.") from exc

    def save_article(self, topic, language, style, length, audience, content):
        title = next((line.lstrip("# ").strip() for line in content.splitlines() if line.strip()), "Untitled article")[:240]
        article_id, created_at = str(uuid.uuid4()), _timestamp()
        try:
            with self._connection() as connection:
                connection.execute(
                    """INSERT INTO articles
                       (id, title, topic, language, style, length, audience, content, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (article_id, title, topic, language, style, length, audience, content, created_at),
                )
            return {
                "id": article_id, "title": title, "topic": topic, "language": language,
                "style": style, "length": length, "audience": audience, "created_at": created_at,
            }
        except (OSError, sqlite3.Error) as exc:
            raise ArticleDatabaseError("Generated article could not be saved to the local history.") from exc

    def list_articles(self):
        try:
            with self._connection() as connection:
                rows = connection.execute(
                    """SELECT id, title, topic, language, style, length, audience, created_at
                       FROM articles ORDER BY created_at DESC, id DESC"""
                ).fetchall()
                return [dict(row) for row in rows]
        except (OSError, sqlite3.Error) as exc:
            raise ArticleDatabaseError("Article history could not be loaded from the local database.") from exc

    def get_article(self, article_id):
        try:
            with self._connection() as connection:
                row = connection.execute(
                    """SELECT id, title, topic, language, style, length, audience, content, created_at
                       FROM articles WHERE id = ?""",
                    (article_id,),
                ).fetchone()
                if row is None:
                    raise ArticleNotFound("Article was not found in history.")
                return dict(row)
        except ArticleNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise ArticleDatabaseError("Article could not be opened from the local history.") from exc

    def delete_article(self, article_id):
        try:
            with self._connection() as connection:
                cursor = connection.execute("DELETE FROM articles WHERE id = ?", (article_id,))
                if cursor.rowcount == 0:
                    raise ArticleNotFound("Article was not found in history.")
        except ArticleNotFound:
            raise
        except (OSError, sqlite3.Error) as exc:
            raise ArticleDatabaseError("Article could not be deleted from the local history.") from exc
