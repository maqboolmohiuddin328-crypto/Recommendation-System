from typing import Optional
from supabase import AClient

supabase_client: Optional[AClient] = None

def get_supabase_client() -> AClient:
    return supabase_client
