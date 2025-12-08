from typing import Dict, Any, List
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIM = 384

def get_embedding(text: str) -> List[float]:
    """
    Generate a dense embedding vector for the given text using all-MiniLM-L6-v2.
    """

    embedding = model.encode(text, normalize_embeddings=True)

    return embedding.tolist()

def get_user_embedding(signals: Dict[str, Any]) -> List[float]:
    """
    Convert raw user signals (genres, platforms, watchlist, events)
    into a single dense embedding using all-MiniLM-L6-v2.

    Strategy:
    - Build a natural-language profile description from signals
    - Encode that description with the sentence-transformers model
    - Return the embedding as a Python list[float]
    """

    genres = signals.get("genres") or []
    platforms = signals.get("platforms") or []
    watchlist = signals.get("watchlist") or []
    events = signals.get("events") or []

    # genres/platforms are sometimes arrays of objects; normalize to plain strings
    # if you kept them as jsonb_build_object('genre', g) earlier, map them
    if genres and isinstance(genres[0], dict):
        genres = [g.get("genre") for g in genres if isinstance(g, dict) and g.get("genre")]
    if platforms and isinstance(platforms[0], dict):
        platforms = [p.get("platform") for p in platforms if isinstance(p, dict) and p.get("platform")]

    text_parts: List[str] = []

    if genres:
        text_parts.append("Preferred genres: " + ", ".join(genres))

    if platforms:
        text_parts.append("Preferred streaming platforms: " + ", ".join(platforms))

    if watchlist:
        text_parts.append(f"Has {len(watchlist)} items in their watchlist.")

    if events:
        type_counts = {}
        for ev in events:
            etype = None
            if isinstance(ev, dict):
                etype = ev.get("event_type")
            if etype:
                type_counts[etype] = type_counts.get(etype, 0) + 1

        if type_counts:
            summary = ", ".join(f"{k} x{v}" for k, v in type_counts.items())
            text_parts.append(f"Interaction patterns: {summary}")

    if not text_parts:
        text_parts.append("New user with no viewing history or preferences.")

    profile_text = " ".join(text_parts)
    print("Text parts for embedding:", text_parts)

    print("Profile text for embedding:", profile_text)

    # Generate normalized embedding (unit vector)
    embedding = model.encode(profile_text, normalize_embeddings=True)

    # Safety: ensure it's a plain list[float]
    return embedding.tolist()

def get_title_embedding(title: str, synopsis: str | None, cast: list[str], crew: list[str]) -> list[float]:
    """
    Create a dense embedding vector for a movie/series using all-MiniLM-L6-v2.
    """

    # Build descriptive text
    text_parts = [title]

    if synopsis:
        text_parts.append(synopsis)

    if cast:
        text_parts.append("Cast: " + ", ".join(cast))

    if crew:
        text_parts.append("Crew: " + ", ".join(crew))

    full_text = ". ".join(text_parts)

    # Generate normalized embedding vector
    embedding = model.encode(full_text, normalize_embeddings=True)

    return embedding.tolist()