
import sys
from pathlib import Path

from sentence_transformers import SentenceTransformer


# Find the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Make project modules importable
sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.repository_loader import extract_source_files
from src.ingestion.code_chunker import chunk_repository


# Embedding model configuration
MODEL_NAME = "all-MiniLM-L6-v2"

print("Loading embedding model...")

model = SentenceTransformer(MODEL_NAME)

print("Embedding model loaded successfully!")


def generate_embeddings(chunks: list) -> list:
    """
    Generate embeddings for all code chunks.
    """

    if not chunks:
        print("No chunks available for embedding.")
        return []

    code_texts = [
        chunk["content"]
        for chunk in chunks
    ]

    print("\nGenerating embeddings...")

    embeddings = model.encode(
        code_texts,
        show_progress_bar=True,
        convert_to_numpy=True
    )

    embedded_chunks = []

    for chunk, embedding in zip(chunks, embeddings):

        embedded_chunks.append({
            "file_path": chunk["file_path"],
            "chunk_index": chunk["chunk_index"],
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
            "content": chunk["content"],
            "embedding": embedding.tolist()
        })

    print("\nEmbedding generation completed!")
    print(f"Total embeddings generated: {len(embedded_chunks)}")

    return embedded_chunks


if __name__ == "__main__":

    # Locate the downloaded repository
    repository_path = (
        PROJECT_ROOT / "data" / "repositories" / "requests"
    )

    if not repository_path.exists():

        print("Repository not found!")
        print("Run repository_loader.py first.")

    else:

        # Step 1: Extract repository files
        extracted_files = extract_source_files(repository_path)

        # Step 2: Divide files into chunks
        chunks = chunk_repository(extracted_files)

        # Step 3: Generate embeddings
        embedded_chunks = generate_embeddings(chunks)

        # Display a preview
        if embedded_chunks:

            first_chunk = embedded_chunks[0]

            print("\n========== FINAL PREVIEW ==========")

            print("File:", first_chunk["file_path"])

            print(
                "Lines:",
                first_chunk["start_line"],
                "-",
                first_chunk["end_line"]
            )

            print(
                "Vector dimensions:",
                len(first_chunk["embedding"])
            )

            print(
                "First 10 numbers:",
                first_chunk["embedding"][:10]
            )

            print(
                "\nTotal embedded chunks:",
                len(embedded_chunks)
            )
