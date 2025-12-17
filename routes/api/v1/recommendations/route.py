from dependencies.supabase import get_supabase_client
from dependencies.redis import get_cache, set_cache
from schemas.response_schema import ResponseSchema
from utils.cache import generate_cache_key
from utils.embeddings import get_embedding
from fastapi import APIRouter, Depends
from supabase import AClient
import json, traceback

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


def indent(text, spaces=4):
    pad = " " * spaces
    return "\n".join(pad + line for line in text.splitlines())


def build_title_block(row):
    """Single compact builder for watchlist/event title strings."""
    genres = " ".join(row.get("genres", []))
    keywords = " ".join(row.get("keywords", []))

    base = [
        f"{row['name']}",
        f"- Synopsys: {row.get('synopsis', '')}",
        f"- Keywords: {keywords}",
        f"- Genres: {genres}",
        "- Cast:",
    ]
    cast_block = [f"  {i}. {member}" for i, member in enumerate(row.get("cast", []), 1)]
    return "\n".join(base + cast_block)


@router.get("/{profile_id}")
async def get_recommendations(
    profile_id: str, limit: int = 20, supabase: AClient = Depends(get_supabase_client)
):
    """
    Generate personalized recommendations for a user profile.
    Cached for 10 minutes to improve performance.
    """

    cache_key = generate_cache_key("recommendations", profile_id, limit=limit)

    cached = await get_cache(cache_key)
    if cached:
        try:
            c = json.loads(cached)
            return ResponseSchema(**c)
        except:
            pass

    try:
        resp = await supabase.rpc(
            "get_user_data", {"p_profile_id": profile_id}
        ).execute()

        data = resp.data
        if not data:
            return ResponseSchema(
                status_code=404, message="Profile not found or no data."
            )

        profile = data["profile"]
        watchlist = data["watchlist"]
        events = data["events"]

        user_text = f"""{profile["name"]}
- Birth Year: {profile["birth_year"]}
- Country: {profile["country"]}
- Preferred Genres: {", ".join(profile["preferred_genres"])}
- Preferred Platforms: {", ".join(profile["preferred_platforms"])}
"""

        # ---------------------------
        # WATCHLIST WITH INDENTED TITLES
        # ---------------------------
        if not watchlist:
            user_text += "- Watchlist: No Titles\n"
        else:
            user_text += "- Watchlist:\n"
            for i, item in enumerate(watchlist, 1):
                title_block = (
                    indent(build_title_block(item)) if item else "    (Not Found)"
                )
                user_text += (
                    f"  {i}. ({item['status']} - {item['timestamp']})\n{title_block}\n"
                )

        # ---------------------------
        # EVENTS WITH INDENTED TITLES
        # ---------------------------
        if not events:
            user_text += "- Events: No Titles\n"
        else:
            user_text += "- Events:\n"
            for i, e in enumerate(events, 1):
                block = indent(build_title_block(e))
                user_text += (
                    f"  {i}. {e['event_type']} on {e['platform']} "
                    f"from {e['source']} - {e['timestamp']}\n{block}\n"
                )

        user_embedding = get_embedding(user_text)

        sim = await supabase.rpc(
            "get_similar_titles",
            {
                "p_profile_id": profile_id,
                "user_embedding": user_embedding,
                "limit_count": limit
            },
        ).execute()

        result = {
            "status_code": 200,
            "message": "Recommendations generated successfully",
            "data": sim.data,
        }

        try:
            await set_cache(cache_key, json.dumps(result), expire=600)
        except:
            pass

        return ResponseSchema(**result)
    except Exception as e:
        traceback.print_exc()
        return ResponseSchema(status_code=500, message=str(e))
