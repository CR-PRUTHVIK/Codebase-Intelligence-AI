
import sys
from pathlib import Path

import chromadb


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT))

DATABASE_PATH = PROJECT_ROOT / "data" / "chroma_db"


# ==========================================
# 2. CREATE VECTOR STORE
# ==========================================

def create_vector_store(
    embedded_chunks: list,
    repository_name: str
):
    """
    Store code chunks and embeddings in a separate
    ChromaDB collection for each repository.
    """

    if not embedded_chunks:
        raise ValueError(
            "No embedded chunks available."
        )

    if not repository_name:
        raise ValueError(
            "Repository name cannot be empty."
        )

    # Create collection name
    collection_name = f"{repository_name}_code"

    # Connect to persistent ChromaDB
    client = chromadb.PersistentClient(
        path=str(DATABASE_PATH)
    )

    # Create or access repository collection
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={
            "hnsw:space": "cosine"
        }
    )

    print("\nPreparing ChromaDB collection...")

    # Remove previous records before re-indexing
    if collection.count() > 0:

        collection.delete(
            where={
                "repo_name": repository_name
            }
        )

        print("Previous repository records removed.")

    # ======================================
    # 3. PREPARE DATA
    # ======================================

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for index, chunk in enumerate(embedded_chunks):

        ids.append(
            f"{repository_name}_{index}"
        )

        documents.append(
            chunk["content"]
        )

        embeddings.append(
            chunk["embedding"]
        )

        metadatas.append({

            "repo_name": repository_name,

            "file_path": chunk["file_path"],

            "chunk_index": chunk["chunk_index"],

            "start_line": chunk["start_line"],

            "end_line": chunk["end_line"]

        })

    # ======================================
    # 4. STORE EMBEDDINGS
    # ======================================

    print("\nStoring embeddings in ChromaDB...")

    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    # ======================================
    # 5. DISPLAY SUMMARY
    # ======================================

    total_records = collection.count()

    print("\n========== VECTOR DATABASE SUMMARY ==========")

    print("Repository:", repository_name)

    print("Collection:", collection_name)

    print("Database:", DATABASE_PATH)

    print("Total records:", total_records)

    print("\nVector storage completed successfully!")

    return collection


# ==========================================
# 6. TEST VECTOR STORE
# ==========================================

if __name__ == "__main__":

    client = chromadb.PersistentClient(
        path=str(DATABASE_PATH)
    )

    print("\n========== AVAILABLE COLLECTIONS ==========")

    collections = client.list_collections()

    for collection in collections:

        print(
            "Collection:",
            collection.name
        )

        print(
            "Records:",
            collection.count()
        )

        print("--------------------------------")

