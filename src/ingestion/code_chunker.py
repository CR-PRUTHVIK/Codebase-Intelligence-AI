
from pathlib import Path


# Chunking configuration
CHUNK_SIZE = 80
CHUNK_OVERLAP = 15


def chunk_text(content: str, chunk_size: int = CHUNK_SIZE,
               overlap: int = CHUNK_OVERLAP) -> list:
    """
    Divide source code into smaller chunks with overlapping lines.
    """

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be between 0 and chunk size.")

    lines = content.splitlines()

    chunks = []

    start = 0
    chunk_index = 0

    while start < len(lines):

        end = min(start + chunk_size, len(lines))

        # Extract lines for the current chunk
        chunk_content = "\n".join(lines[start:end])

        if chunk_content.strip():

            chunks.append({
                "chunk_index": chunk_index,
                "start_line": start + 1,
                "end_line": end,
                "content": chunk_content
            })

            chunk_index += 1

        # Move forward while keeping overlapping lines
        start += chunk_size - overlap

    return chunks


def chunk_file(file_data: dict) -> list:
    """
    Divide one source-code file into chunks.
    """

    file_path = file_data["file_path"]
    content = file_data["content"]

    chunks = chunk_text(content)

    processed_chunks = []

    for chunk in chunks:

        processed_chunks.append({
            "file_path": file_path,
            "chunk_index": chunk["chunk_index"],
            "start_line": chunk["start_line"],
            "end_line": chunk["end_line"],
            "content": chunk["content"]
        })

    return processed_chunks


def chunk_repository(extracted_files: list) -> list:
    """
    Divide all extracted repository files into chunks.
    """

    all_chunks = []

    print("\nStarting repository chunking...")

    for file_data in extracted_files:

        file_chunks = chunk_file(file_data)

        all_chunks.extend(file_chunks)

        print(
            f"{file_data['file_path']}: "
            f"{len(file_chunks)} chunks"
        )

    print("\nChunking completed!")
    print(f"Total source files: {len(extracted_files)}")
    print(f"Total chunks created: {len(all_chunks)}")

    return all_chunks


# Test this module independently
if __name__ == "__main__":

    from repository_loader import extract_source_files

    # Locate the previously downloaded repository
    project_root = Path(__file__).resolve().parents[2]

    repository_path = (
        project_root / "data" / "repositories" / "requests"
    )

    if not repository_path.exists():

        print("Repository not found!")
        print("Run repository_loader.py first.")

    else:

        extracted_files = extract_source_files(repository_path)

        chunks = chunk_repository(extracted_files)

        print("\n========== CHUNK PREVIEW ==========")

        if chunks:

            first_chunk = chunks[0]

            print("File:", first_chunk["file_path"])

            print(
                "Lines:",
                first_chunk["start_line"],
                "-",
                first_chunk["end_line"]
            )

            print("\nContent:")
            print(first_chunk["content"][:1000])

        print("\nTotal chunks:", len(chunks))
