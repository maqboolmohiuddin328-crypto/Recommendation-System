from dependencies.supabase import get_supabase_client
from dependencies.redis import get_cache, set_cache
from schemas.response_schema import ResponseSchema
from utils.cache import generate_cache_key
from utils.embeddings import get_embedding
from fastapi import APIRouter, Depends
from supabase import AClient
import json, traceback

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


def indent_block(text, indent="  "):
    return "\n".join(
        indent + line if line.strip() else line for line in text.split("\n")
    )


def build_title_string(row):
    genres = " ".join(row["genres"])
    keywords = " ".join(row["keywords"])

    title_string = f"""{row["name"]}
- Synopsys: {row["synopsis"]}
- Keywords: {keywords}
- Genres: {genres}
- Cast:
"""

    for idx, member in enumerate(row["cast"], start=1):
        title_string += f"""  {idx}. {member}
"""

    #     title_string += "- Crew:\n"

    #     for idx, member in enumerate(row["crew"], start=1):
    #         title_string += f"""  {idx}. {member["name"]}
    #     - Job: {member["job"]}
    #     - Department: {member["department"]}
    # """

    return title_string


@router.get("/{profile_id}")
async def get_recommendations(
    profile_id: str, limit: int = 20, supabase: AClient = Depends(get_supabase_client)
):
    """
    Generate personalized recommendations for a user profile.
    Cached for 10 minutes to improve performance.
    """

    # Generate cache key
    cache_key = generate_cache_key("recommendations", profile_id, limit=limit)

    # Try to get from cache
    cached_data = await get_cache(cache_key)
    if cached_data:
        try:
            cached_response = json.loads(cached_data)
            print(f"✅ Cache hit for {cache_key}")
            return ResponseSchema(
                status_code=cached_response["status_code"],
                message=cached_response["message"],
                data=cached_response["data"],
            )
        except json.JSONDecodeError:
            pass

    try:
        user_data_resp = await supabase.rpc(
            "get_user_data", {"p_profile_id": profile_id}
        ).execute()
        user_data = user_data_resp.data
        if not user_data:
            return ResponseSchema(
                status_code=404,
                message="Profile not found or no user data available",
            )
        print("User data retrieved:", user_data)

        profile = user_data["profile"]
        watchlist = user_data["watchlist"]
        events = user_data["events"]

        preferred_genres = [g.lower() for g in profile["preferred_genres"]]
        preferred_platforms = [p.lower() for p in profile["preferred_platforms"]]

        user_text = f"""{profile["name"]}
- Birth Year: {profile["birth_year"]}
- Country: {profile["country"]}
- Preferred Genres: {", ".join(preferred_genres)}
- Preferred Platforms: {", ".join(preferred_platforms)}
"""

        # ---------------------------
        # WATCHLIST WITH INDENTED TITLES
        # ---------------------------

        if len(watchlist) == 0:
            user_text += "- Watchlist: No Titles in Watchlist\n"
            user_text += "- Events: No Titles in Events\n"
        else:
            user_text += "- Watchlist:\n"

        for i, wl in enumerate(watchlist, start=1):
            if wl:
                raw_block = build_title_string(wl)
                title_block = indent_block(raw_block, indent="    ")
            else:
                title_block = f"    (Title Not Found: {wl})"

            user_text += (
                f"  {i}. ({wl['status']} - {wl['timestamp']})\n{title_block}\n"
            )

        if len(events) == 0:
            user_text += "- Events: No Titles in Events\n"
        else:
            user_text += "- Events:\n"

        # ---------------------------
        # EVENTS WITH INDENTED TITLES
        # ---------------------------
        for i, ev in enumerate(events, start=1):
            if ev:
                raw_block = build_title_string(ev)
                title_block = indent_block(raw_block, indent="    ")
            else:
                title_block = f"    (Title Not Found: {ev})"

            user_text += f"""  {i}. {ev['event_type']} on {ev['platform']} from {ev['source']} - {ev['timestamp']}\n{title_block}\n"""

        user_embedding = get_embedding(user_text)

        similar_titles_resp = await supabase.rpc(
            "get_similar_titles",
            {"profile_id": profile_id, "user_embedding": user_embedding, "limit_count": limit},
        ).execute()
        similar_titles = similar_titles_resp.data

        response = ResponseSchema(
            status_code=200,
            message="Recommendations generated successfully",
            data=similar_titles,
        )

        # Cache the successful response for 10 minutes
        try:
            cache_value = json.dumps(
                {
                    "status_code": 200,
                    "message": "Recommendations generated successfully",
                    "data": similar_titles,
                }
            )
            await set_cache(cache_key, cache_value, expire=600)
            print(f"💾 Cached response for {cache_key}")
        except Exception as cache_error:
            print(f"Failed to cache: {cache_error}")

        return response
    except Exception as e:
        traceback.print_exc()
        return ResponseSchema(status_code=500, message=str(e))
