import math
import os
from collections.abc import Callable
from pathlib import Path

import chromadb
from google import genai
from google.genai import types


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / norm for x in vector]


def make_kb_search_tool() -> Callable[[str], str]:
    base_dir = Path(__file__).resolve().parent.parent
    raw_path = os.getenv(
        "KB_CHROMA_PATH", "../../lab02-knowledge/kb-agent/chroma_data"
    )
    chroma_path = (base_dir / raw_path).resolve()
    collection_name = os.getenv("KB_COLLECTION", "obsidian_kb")
    embed_model = os.getenv("KB_EMBED_MODEL", "gemini-embedding-001")
    embed_dim = int(os.getenv("KB_EMBED_DIM", "768"))
    top_k = int(os.getenv("KB_TOP_K", "4"))
    max_distance = float(os.getenv("KB_MAX_DISTANCE", "0.36"))

    client = chromadb.PersistentClient(path=str(chroma_path))
    col = client.get_collection(name=collection_name)
    genai_client = genai.Client(
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=5)
        )
    )

    def search_knowledge(query: str) -> str:
        """Search the Nom Nom Save Obsidian/Chroma knowledge base for verified project facts.

        Args:
            query: Search query in Ukrainian or English describing the project topic.

        Returns:
            Formatted <fragment> blocks with [[Note#Heading]] citations, or NOT_FOUND.
        """
        resp = genai_client.models.embed_content(
            model=embed_model,
            contents=[query],
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=embed_dim,
            ),
        )
        vec = _normalize(list(resp.embeddings[0].values))
        total = col.count()
        if total == 0:
            return "NOT_FOUND"
        res = col.query(
            query_embeddings=[vec],
            n_results=min(top_k, total),
            include=["documents", "metadatas", "distances"],
        )
        blocks: list[str] = []
        for doc, meta, dist in zip(
            res["documents"][0], res["metadatas"][0], res["distances"][0], strict=True
        ):
            if float(dist) <= max_distance:
                heading = str(meta.get("heading", "")).split(" > ")[-1]
                source = f"[[{meta['title']}#{heading}]]"
                blocks.append(
                    f'<fragment source="{source}" path="{meta["path"]}" '
                    f'distance="{float(dist):.3f}">\n{doc}\n</fragment>'
                )
        return "\n\n".join(blocks) if blocks else "NOT_FOUND"

    return search_knowledge
