from pathlib import Path

from strands.session import SnapshotSessionManager
from strands.storage import LocalFileStorage



SESSION_DIRECTORY = Path(__file__).resolve().parent / "sessions"


def create_session_manager(session_id: str):
    """Create persistent storage for a buyer conversation."""

    if not session_id or not session_id.strip():
        raise ValueError("Session ID cannot be empty.")

    if not all(
        character.isalnum() or character in "-_"
        for character in session_id
    ):
        raise ValueError("Invalid session ID.")

    storage = LocalFileStorage(str(SESSION_DIRECTORY))

    return SnapshotSessionManager(
        session_id=session_id,
        storage=storage,
    )