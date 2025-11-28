# from dependencies.supabase import get_supabase_client
# from schemas.response_schema import ResponseSchema
# from fastapi import APIRouter, Depends
# from datetime import datetime
# from supabase import AClient

# router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


# def compute_similarity(list1, list2):
#     """Return number of overlapping elements between two lists."""
#     if not list1 or not list2:
#         return 0
#     return len(set([x.lower() for x in list1]) & set([x.lower() for x in list2]))


# @router.get("/{profile_id}")
# async def get_recommendations(
#     profile_id: str, limit: int = 20, supabase: AClient = Depends(get_supabase_client)
# ):
#     """
#     HYBRID RECOMMENDATION ENGINE

#     Ranking factors:
#         - Preferred Genres
#         - Preferred Platforms (MANDATORY FILTER)
#         - Country Availability
#         - Watchlist similarity
#         - Event history similarity
#         - Popularity bonus
#         - Age-based Recency Model (accurate)
#     """
#     try:
#         # ---------------------------------------------------------------------
#         # 1. Fetch RAW structured user signals
#         # ---------------------------------------------------------------------
#         raw_resp = await supabase.rpc(
#             "get_user_data_raw", {"p_profile_id": profile_id}
#         ).execute()

#         if not raw_resp.data:
#             return ResponseSchema(
#                 status_code=404,
#                 message="User not found",
#                 data={}
#             )

#         user_raw = raw_resp.data
#         profile = user_raw["profile"]

#         preferred_genres = [g.lower() for g in profile["preferred_genres"]]
#         preferred_platforms = [p.lower() for p in profile["preferred_platforms"]]
#         user_country = profile["country"]
#         user_birth_year = profile["birth_year"]
#         current_year = datetime.now().year
#         user_age = current_year - user_birth_year

#         watchlist = user_raw["watchlist"]
#         events = user_raw["events"]

#         watched_ids = {w["id"] for w in watchlist}
#         event_ids = {e["id"] for e in events}
#         exclude_ids = watched_ids | event_ids

#         # ---------------------------------------------------------------------
#         # 2. Fetch Titles + Availability Data
#         # ---------------------------------------------------------------------
#         titles_resp = await supabase.table("titles").select("*").execute()
#         titles = titles_resp.data

#         availability_resp = await supabase.table("title_availability").select("*").eq("is_available", True).execute()
#         availability = availability_resp.data

#         availability_map = {}
#         for av in availability:
#             tid = av["title_id"]
#             availability_map.setdefault(tid, []).append(av)

#         ranked_results = []

#         # ---------------------------------------------------------------------
#         # 3. Score each title
#         # ---------------------------------------------------------------------
#         for t in titles:
#             t_id = t["id"]

#             # Skip watched or already interacted
#             if t_id in exclude_ids:
#                 continue

#             t_genres = [g.lower() for g in (t["genres"] or [])]
#             release_year = t["release_year"]
#             title_avail_list = availability_map.get(t_id, [])

#             # -----------------------------------------------------------------
#             # A. Mandatory Platform Filter
#             # -----------------------------------------------------------------
#             platform_matches = [
#                 av for av in title_avail_list
#                 if av["platform"].lower() in preferred_platforms
#             ]

#             if len(platform_matches) == 0:
#                 continue  # DO NOT show titles outside user's platforms

#             # -----------------------------------------------------------------
#             # B. Genre Match
#             # -----------------------------------------------------------------
#             genre_score = compute_similarity(preferred_genres, t_genres) * 3

#             # -----------------------------------------------------------------
#             # C. Watchlist Similarity
#             # -----------------------------------------------------------------
#             wl_score = 0
#             for wl in watchlist:
#                 wl_genres = [g.lower() for g in (wl["genres"] or [])]
#                 wl_score += compute_similarity(wl_genres, t_genres) * 2

#             # -----------------------------------------------------------------
#             # D. Event Similarity
#             # -----------------------------------------------------------------
#             ev_score = 0
#             for ev in events:
#                 ev_genres = [g.lower() for g in (ev["genres"] or [])]
#                 ev_score += compute_similarity(ev_genres, t_genres)

#             # -----------------------------------------------------------------
#             # E. Popularity Bonus
#             # -----------------------------------------------------------------
#             popularity_score = (t["popularity"] or 0) * 0.08

#             # -----------------------------------------------------------------
#             # F. Age-Based Recency Model
#             # -----------------------------------------------------------------
#             recency_score = 0

#             if release_year:
#                 title_age = current_year - release_year
#                 age_diff = abs(user_age - title_age)

#                 # Age affinity
#                 if age_diff < 5:
#                     recency_score += 7
#                 elif age_diff < 10:
#                     recency_score += 5
#                 elif age_diff < 20:
#                     recency_score += 3
#                 else:
#                     recency_score += 1

#                 # Nostalgia bonus (ages 25–50)
#                 if 25 <= user_age <= 50:
#                     if (user_birth_year + 12) <= release_year <= (user_birth_year + 22):
#                         recency_score += 6

#                 # Modern movie bias (for younger audience)
#                 if user_age <= 30 and release_year >= current_year - 2:
#                     recency_score += 4

#                 # Kids old-movie penalty
#                 if user_age <= 15 and release_year < 2010:
#                     recency_score -= 5

#             # -----------------------------------------------------------------
#             # G. Platform + Country Score
#             # -----------------------------------------------------------------
#             platform_score = 0
#             country_score = 0

#             for av in platform_matches:
#                 platform_score += 6  # since platform match is mandatory

#                 if av["countries"]:
#                     if user_country.lower() in [c.lower() for c in av["countries"]]:
#                         country_score += 8

#             # -----------------------------------------------------------------
#             # FINAL SCORE
#             # -----------------------------------------------------------------
#             final_score = (
#                 genre_score +
#                 wl_score +
#                 ev_score +
#                 popularity_score +
#                 recency_score +
#                 platform_score +
#                 country_score
#             )

#             ranked_results.append({
#                 "title_id": t_id,
#                 "name": t["name"],
#                 "genres": t["genres"],
#                 "popularity": t["popularity"],
#                 "release_year": release_year,
#                 "availability": title_avail_list,
#                 "score": final_score
#             })

#         ranked_results.sort(key=lambda x: x["score"], reverse=True)
#         recommendations = ranked_results[:limit]

#         return ResponseSchema(
#             message="Recommendations generated successfully",
#             status_code=200,
#             data=recommendations,
#         )

#     except Exception as e:
#         return ResponseSchema(status_code=500, message=str(e))


from dependencies.supabase import get_supabase_client
from schemas.response_schema import ResponseSchema
from fastapi import APIRouter, Depends
from datetime import datetime
from supabase import AClient
import asyncio

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


def compute_similarity(list1, list2):
    if not list1 or not list2:
        return 0
    return len(set(x.lower() for x in list1) & set(x.lower() for x in list2))


@router.get("/{profile_id}")
async def get_recommendations(
    profile_id: str, limit: int = 20, supabase: AClient = Depends(get_supabase_client)
):
    """
    EXTREME PERFORMANCE VERSION
    - Single batched queries
    - Only required fields
    - Mandatory platform filtering in SQL
    - Age-based scoring
    """
    try:
        # ---------------------------------------------------------------
        # 1) GET USER DATA (RAW JSON) + TITLES (WITH AVAILABILITY)
        #    Run in parallel using asyncio.gather
        # ---------------------------------------------------------------
        user_data_task = supabase.rpc(
            "get_user_data_raw", {"p_profile_id": profile_id}
        ).execute()

        # Titles + availability in one JOIN call
        titles_task = supabase.table("titles").select(
            """
            id,
            name,
            genres,
            popularity,
            release_year,
            title_availability (
                platform,
                countries,
                countries_code,
                is_available
            )
            """
        ).execute()

        user_resp, titles_resp = await asyncio.gather(user_data_task, titles_task)

        # ---------------------------------------------------------------
        # 2) Validate user
        # ---------------------------------------------------------------
        user_raw = user_resp.data
        if not user_raw:
            return ResponseSchema(
                status_code=404, message="User not found", data={}
            )

        profile = user_raw["profile"]
        watchlist = user_raw["watchlist"]
        events = user_raw["events"]

        preferred_genres = [g.lower() for g in profile["preferred_genres"]]
        preferred_platforms = [p.lower() for p in profile["preferred_platforms"]]
        user_country = profile["country"]
        user_birth_year = profile["birth_year"]
        user_age = datetime.now().year - user_birth_year

        watched_ids = {w["id"] for w in watchlist}
        event_ids = {e["id"] for e in events}
        exclude_ids = watched_ids | event_ids

        titles = titles_resp.data

        ranked = []

        # ---------------------------------------------------------------
        # 3) SCORE TITLES (FASTEST POSSIBLE PYTHON LOOP)
        # ---------------------------------------------------------------
        for t in titles:
            t_id = t["id"]

            if t_id in exclude_ids:
                continue

            t_genres = [g.lower() for g in (t["genres"] or [])]
            release_year = t["release_year"]

            availability = t.get("title_availability") or []

            # -----------------------------------------------------------
            # Mandatory platform filter
            # -----------------------------------------------------------
            valid_avails = [
                av for av in availability
                if av["is_available"] is True
                and av["platform"].lower() in preferred_platforms
            ]

            if not valid_avails:
                continue

            # -----------------------------------------------------------
            # A. Genre score
            # -----------------------------------------------------------
            genre_score = compute_similarity(preferred_genres, t_genres) * 3

            # -----------------------------------------------------------
            # B. Watchlist similarity score
            # -----------------------------------------------------------
            wl_score = 0
            for wl in watchlist:
                wl_score += compute_similarity(
                    [g.lower() for g in wl["genres"]], t_genres
                ) * 2

            # -----------------------------------------------------------
            # C. Event similarity
            # -----------------------------------------------------------
            ev_score = 0
            for ev in events:
                ev_score += compute_similarity(
                    [g.lower() for g in ev["genres"]], t_genres
                )

            # -----------------------------------------------------------
            # D. Popularity bonus
            # -----------------------------------------------------------
            popularity_score = (t["popularity"] or 0) * 0.08

            # -----------------------------------------------------------
            # E. Age-Based Recency Model
            # -----------------------------------------------------------
            recency_score = 0
            if release_year:
                title_age = datetime.now().year - release_year
                age_diff = abs(user_age - title_age)

                # Closer to user's age = more relatable
                if age_diff < 5:
                    recency_score += 7
                elif age_diff < 10:
                    recency_score += 5
                elif age_diff < 20:
                    recency_score += 3
                else:
                    recency_score += 1

                # Nostalgia (for ages 25–50)
                if 25 <= user_age <= 50:
                    if (user_birth_year + 12) <= release_year <= (user_birth_year + 22):
                        recency_score += 6

                # Modern movies for young users
                if user_age <= 30 and release_year >= datetime.now().year - 2:
                    recency_score += 4

                # Avoid very old movies for kids
                if user_age <= 15 and release_year < 2010:
                    recency_score -= 5

            # -----------------------------------------------------------
            # F. Platform + Country score
            # -----------------------------------------------------------
            platform_score = 6 * len(valid_avails)
            country_score = 0

            for av in valid_avails:
                if user_country.lower() in [c.lower() for c in av["countries"]]:
                    country_score += 8

            # -----------------------------------------------------------
            # FINAL SCORE
            # -----------------------------------------------------------
            score = (
                genre_score +
                wl_score +
                ev_score +
                popularity_score +
                recency_score +
                platform_score +
                country_score
            )

            ranked.append({
                "title_id": t_id,
                "name": t["name"],
                "genres": t["genres"],
                "popularity": t["popularity"],
                "release_year": release_year,
                "availability": availability,
                "score": score
            })

        # Final ranking
        ranked.sort(key=lambda x: x["score"], reverse=True)
        recommendations = ranked[:limit]

        return ResponseSchema(
            status_code=200,
            message="Recommendations generated successfully",
            data=recommendations,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
