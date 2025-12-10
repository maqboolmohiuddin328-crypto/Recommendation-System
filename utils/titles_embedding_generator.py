"""
Title Embedding Generator Module

This module provides a professional, OOP-based solution for generating and managing
title embeddings using sentence transformers and storing them in Supabase.
"""

import logging
import os
from dataclasses import dataclass
from typing import Dict, List, Optional
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from supabase import Client, create_client


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


@dataclass
class EmbeddingConfig:
    """Configuration for embedding generation."""

    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    batch_size: int = 1000
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None

    def __post_init__(self):
        """Load environment variables if not provided."""
        if not self.supabase_url:
            self.supabase_url = os.getenv("SUPABASE_URL")
        if not self.supabase_key:
            self.supabase_key = os.getenv("SUPABASE_KEY")

        if not self.supabase_url or not self.supabase_key:
            raise ValueError("Supabase URL and Key must be provided")


class SupabaseService:
    """Service class for Supabase operations."""

    def __init__(self, config: EmbeddingConfig):
        """
        Initialize Supabase service.

        Args:
            config: Configuration object containing Supabase credentials
        """
        self.client: Client = create_client(config.supabase_url, config.supabase_key)
        logger.info("Supabase client initialized successfully")

    def get_total_titles_count(self) -> int:
        """
        Get the total count of titles in the database.

        Returns:
            Total number of titles
        """
        try:
            response = self.client.table("titles").select("id", count="exact").execute()
            return response.count
        except Exception as e:
            logger.error(f"Error fetching total titles count: {e}")
            raise

    def get_total_embeddings_count(self) -> int:
        """
        Get the total count of title embeddings in the database.

        Returns:
            Total number of embeddings
        """
        try:
            response = (
                self.client.table("title_embeddings")
                .select("id", count="exact")
                .execute()
            )
            return response.count
        except Exception as e:
            logger.error(f"Error fetching total embeddings count: {e}")
            raise

    def fetch_titles_without_embeddings(
        self, offset: int, limit: int
    ) -> List[Dict[str, any]]:
        """
        Fetch titles that don't have embeddings.

        Args:
            offset: Starting position
            limit: Number of records to fetch

        Returns:
            List of title records without embeddings
        """
        try:
            response = (
                self.client.table("titles")
                .select("id, title_embeddings!left(title_id)")
                .range(offset, offset + limit - 1)
                .is_("title_embeddings", None)
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Error fetching titles without embeddings: {e}")
            raise

    def fetch_title_details(self, title_id: str) -> Dict[str, any]:
        """
        Fetch detailed information for a specific title.

        Args:
            title_id: ID of the title to fetch

        Returns:
            Title details including availability information
        """
        try:
            response = (
                self.client.table("titles")
                .select("*, title_availability!left(*)")
                .eq("id", title_id)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Error fetching title details for ID {title_id}: {e}")
            raise

    def insert_embedding(self, title_id: str, embedding: List[float]) -> None:
        """
        Insert an embedding into the database.

        Args:
            title_id: ID of the title
            embedding: Embedding vector
        """
        try:
            self.client.table("title_embeddings").insert(
                {
                    "title_id": title_id,
                    "embedding": embedding,
                    "dimension": len(embedding),
                }
            ).execute()
            logger.debug(f"Inserted embedding for title ID: {title_id}")
        except Exception as e:
            logger.error(f"Error inserting embedding for title ID {title_id}: {e}")
            raise


class TitleTextBuilder:
    """Builder class for creating title text representations."""

    @staticmethod
    def build_title_block(title_data: Dict[str, any]) -> str:
        """
        Build a comprehensive text block for a title.

        Args:
            title_data: Dictionary containing title information

        Returns:
            Formatted string representation of the title
        """
        genres = " ".join(title_data.get("genres", []))
        keywords = " ".join(title_data.get("keywords", []))

        base_info = [
            f"{title_data['name']}",
            f"- Synopsys: {title_data.get('synopsis', '')}",
            f"- Keywords: {keywords}",
            f"- Genres: {genres}",
            "- Cast:",
        ]

        cast_info = [
            f"  {idx}. {member}"
            for idx, member in enumerate(title_data.get("cast", []), 1)
        ]

        availability_info = ["- Availability:"]
        for idx, availability in enumerate(
            title_data.get("title_availability", []), 1
        ):
            availability_info.extend(
                [
                    f"  {idx}. {availability['platform']}",
                    f"    - Countries: {', '.join(availability['countries'])}",
                    f"    - Link: {availability['deep_link']}",
                ]
            )

        return "\n".join(base_info + cast_info + availability_info)


class TitleEmbeddingGenerator:
    """Main class for generating and managing title embeddings."""

    # from sentence_transformers import SentenceTransformer
    # model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    
    def __init__(self, config: Optional[EmbeddingConfig] = None):
        """
        Initialize the embedding generator.

        Args:
            config: Configuration object (creates default if not provided)
        """
        load_dotenv()
        self.config = config or EmbeddingConfig()
        self.supabase_service = SupabaseService(self.config)
        self.text_builder = TitleTextBuilder()
        self.model: Optional[SentenceTransformer] = None
        logger.info("TitleEmbeddingGenerator initialized")

    def _load_model(self) -> None:
        """Load the sentence transformer model."""
        if not self.model:
            logger.info(f"Loading model: {self.config.model_name}")
            self.model = SentenceTransformer(self.config.model_name)
            logger.info("Model loaded successfully")

    def _fetch_all_missing_title_ids(self, total_titles: int) -> List[str]:
        """
        Fetch all title IDs that are missing embeddings.

        Args:
            total_titles: Total number of titles to process

        Returns:
            List of title IDs without embeddings
        """
        ids = []
        offset = 0

        while offset < total_titles:
            logger.info(f"Fetching titles without embeddings (offset: {offset})")
            titles = self.supabase_service.fetch_titles_without_embeddings(
                offset, self.config.batch_size
            )
            ids.extend([item["id"] for item in titles])
            offset += self.config.batch_size

        logger.info(f"Found {len(ids)} titles without embeddings")
        return ids

    def _generate_embedding_for_title(self, title_id: str) -> List[float]:
        """
        Generate embedding for a single title.

        Args:
            title_id: ID of the title

        Returns:
            Embedding vector
        """
        title_data = self.supabase_service.fetch_title_details(title_id)
        title_text = self.text_builder.build_title_block(title_data)
        print("Title text for embedding:", title_text)
        embedding = self.model.encode(title_text)
        return embedding.tolist()

    def _process_and_insert_embeddings(self, title_ids: List[str]) -> None:
        """
        Process and insert embeddings for all title IDs.

        Args:
            title_ids: List of title IDs to process
        """
        total = len(title_ids)
        logger.info(f"Starting embedding generation for {total} titles")

        for idx, title_id in enumerate(title_ids, 1):
            try:
                logger.info(f"Processing title {idx}/{total} (ID: {title_id})")
                embedding = self._generate_embedding_for_title(title_id)
                self.supabase_service.insert_embedding(title_id, embedding)
            except Exception as e:
                logger.error(
                    f"Failed to process title {title_id}: {e}", exc_info=True
                )
                continue

        logger.info("All embeddings processed successfully")

    def generate_missing_embeddings(self) -> None:
        """Main method to generate all missing embeddings."""
        try:
            logger.info("Starting embedding generation process")

            # Check counts
            total_titles = self.supabase_service.get_total_titles_count()
            total_embeddings = self.supabase_service.get_total_embeddings_count()

            logger.info(
                f"Total titles: {total_titles}, Total embeddings: {total_embeddings}"
            )

            if total_titles <= total_embeddings:
                logger.info("All titles already have embeddings. Nothing to do.")
                return

            # Load model
            self._load_model()

            # Fetch missing IDs
            missing_ids = self._fetch_all_missing_title_ids(total_titles)

            if not missing_ids:
                logger.info("No missing embeddings found")
                return

            # Process embeddings
            self._process_and_insert_embeddings(missing_ids)

            logger.info("Embedding generation completed successfully")

        except Exception as e:
            logger.error(f"Error in embedding generation process: {e}", exc_info=True)
            raise


def main():
    """Entry point for the script."""
    try:
        generator = TitleEmbeddingGenerator()
        generator.generate_missing_embeddings()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
