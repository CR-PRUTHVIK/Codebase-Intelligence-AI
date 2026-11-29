
import re
import sys
from pathlib import Path

import chromadb


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(PROJECT_ROOT))

from src.rag.embedding_generator import model

DATABASE_PATH = PROJECT_ROOT / "data" / "chroma_db"


# ==========================================
# 2. VALIDATE REPOSITORY ID
# ==========================================

def validate_repository_id(repository_id: str) -> str:

    if not repository_id:
        raise ValueError("Repository ID cannot be empty.")

    repository_id = repository_id.strip().lower()

    if not re.fullmatch(r"[a-z0-9_-]{1,50}", repository_id):
        raise ValueError("Invalid repository ID.")

    return repository_id


# ==========================================
# 3. NORMALIZE FILE PATH
# ==========================================

def normalize_file_path(file_path: str) -> str:

    return str(Path(file_path.strip()))


# ==========================================
# 4. CONNECT TO CHROMADB
# ==========================================

def get_repository_collection(repository_id: str):

    repository_id = validate_repository_id(repository_id)

    collection_name = f"{repository_id}_code"

    client = chromadb.PersistentClient(
        path=str(DATABASE_PATH)
    )

    try:
        collection = client.get_collection(
            name=collection_name
        )

    except Exception as error:
        raise ValueError(
            f"Repository '{repository_id}' has not been indexed."
        ) from error

    return collection


# ==========================================
# 5. SEMANTIC CODE SEARCH
# ==========================================

def search_code(
    question: str,
    repository_id: str = "requests",
    top_k: int = 12,
    file_path: str = None
) -> list:

    if not question or not question.strip():
        return []

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    collection = get_repository_collection(repository_id)

    print("\nConnecting to ChromaDB...")

    if collection.count() == 0:
        return []

    # Generate question embedding
    print("\nConverting question into an embedding...")

    question_embedding = model.encode(
        question,
        convert_to_numpy=True
    )

    # Prepare file filter
    search_filter = None

    if file_path:

        normalized_path = normalize_file_path(file_path)

        search_filter = {
            "file_path": normalized_path
        }

        print("\nFile-specific search enabled.")
        print("Selected file:", normalized_path)

    # Search ChromaDB
    print(
        f"\nSearching ChromaDB collection: {collection.name}"
    )

    query_arguments = {
        "query_embeddings": [
            question_embedding.tolist()
        ],
        "n_results": top_k,
        "include": [
            "documents",
            "metadatas",
            "distances"
        ]
    }

    if search_filter:
        query_arguments["where"] = search_filter

    results = collection.query(**query_arguments)

    # Process results
    retrieved_chunks = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):

        if not document or not metadata:
            continue

        retrieved_chunks.append({
            "content": document,
            "file_path": metadata["file_path"],
            "chunk_index": metadata.get("chunk_index", 0),
            "start_line": metadata["start_line"],
            "end_line": metadata["end_line"],
            "distance": distance
        })

    print(
        f"\nRetrieved {len(retrieved_chunks)} code chunks."
    )

    return retrieved_chunks


# ==========================================
# 6. RETRIEVE ALL CHUNKS FROM ONE FILE
# ==========================================

def get_file_chunks(
    repository_id: str,
    file_path: str
) -> list:

    if not file_path or not file_path.strip():
        raise ValueError("File path cannot be empty.")

    collection = get_repository_collection(repository_id)

    normalized_path = normalize_file_path(file_path)

    print("\nRetrieving all chunks from:", normalized_path)

    # Try the normalized path first.
    # Also try the other slash format for compatibility.

    possible_paths = [
        normalized_path,
        normalized_path.replace("\\", "/"),
        normalized_path.replace("/", "\\")
    ]

    all_chunks = []

    for path in dict.fromkeys(possible_paths):

        results = collection.get(
            where={
                "file_path": path
            },
            include=[
                "documents",
                "metadatas"
            ]
        )

        if results["documents"]:
            all_chunks = list(zip(
                results["documents"],
                results["metadatas"]
            ))
            break

    if not all_chunks:
        print("\nNo chunks found for this file.")
        return []

    retrieved_chunks = []

    for document, metadata in all_chunks:

        if not document or not metadata:
            continue

        retrieved_chunks.append({
            "content": document,
            "file_path": metadata["file_path"],
            "chunk_index": metadata.get("chunk_index", 0),
            "start_line": metadata["start_line"],
            "end_line": metadata["end_line"],
            "distance": None
        })

    # Restore the original chunk order.
    retrieved_chunks.sort(
        key=lambda chunk: (
            chunk["chunk_index"],
            chunk["start_line"]
        )
    )

    print(
        f"\nRetrieved all {len(retrieved_chunks)} chunks."
    )

    return retrieved_chunks


# ==========================================
# 7. TEST RETRIEVER
# ==========================================

if __name__ == "__main__":

    print("\n========== CODEBASE SEMANTIC SEARCH ==========")

    repository_id = input(
        "\nEnter repository ID: "
    ).strip()

    question = input(
        "\nEnter your question: "
    ).strip()

    file_path = input(
        "\nEnter file path (leave empty for entire repository): "
    ).strip()

    try:

        results = search_code(
            question,
            repository_id=repository_id,
            top_k=12,
            file_path=file_path if file_path else None
        )

        print("\n========== SEARCH RESULTS ==========")

        for index, result in enumerate(results, start=1):

            print(f"\nResult {index}")

            print("File:", result["file_path"])

            print(
                "Lines:",
                result["start_line"],
                "-",
                result["end_line"]
            )

            print("Distance:", result["distance"])

            print("\nCode:")
            print(result["content"])

    except Exception as error:

        print("\nSearch error:")
        print(error)
