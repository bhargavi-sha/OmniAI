class APIError(Exception):
    def __init__(self, message, status_code=400, code="bad_request"):
        super().__init__(message)
        self.message, self.status_code, self.code = message, status_code, code


class LMStudioError(Exception):
    pass


class LMStudioUnavailable(LMStudioError):
    pass


class ChatDatabaseError(Exception):
    """Raised when persistent chat history cannot be accessed."""


class ConversationNotFound(Exception):
    """Raised when an operation references a conversation that does not exist."""


class ArticleDatabaseError(Exception):
    """Raised when article history cannot be accessed in the local database."""


class ArticleNotFound(Exception):
    """Raised when an article history entry does not exist."""


class DocumentDatabaseError(Exception):
    """Raised when document metadata or extracted pages cannot be accessed."""


class DocumentNotFound(Exception):
    """Raised when a requested document is not in the local database."""


class EmbeddingServiceError(Exception):
    """Raised when local embedding or vector-store operations fail."""


class InferenceBusyError(Exception):
    """Raised when another local model is using the single inference slot."""
