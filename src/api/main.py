
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from src.ingestion.repository_loader import load_repository
from src.ingestion.code_chunker import chunk_repository
from src.rag.embedding_generator import generate_embeddings
from src.rag.vector_store import create_vector_store
from src.rag.answer_generator import generate_answer


# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"


app = FastAPI(
    title="Codebase Intelligence API",
    description="AI-powered codebase question-answering API",
    version="1.0.0"
)


# ==========================================
# 2. REQUEST MODELS
# ==========================================

class ChatRequest(BaseModel):
    question: str
    repository_id: str = "requests"


class RepositoryRequest(BaseModel):
    github_url: str


# ==========================================
# 3. HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# ==========================================
# 4. CONNECT AND INDEX REPOSITORY
# ==========================================

@app.post("/api/repository/connect")
def connect_repository(request: RepositoryRequest):

    github_url = request.github_url.strip()

    if not github_url:
        raise HTTPException(
            status_code=400,
            detail="GitHub URL cannot be empty."
        )

    try:

        # Step 1: Clone and extract repository
        print("\nConnecting repository...")

        result = load_repository(github_url)

        repository_path = Path(
            result["repository_path"]
        )

        # Step 2: Create repository identifier
        repository_name = repository_path.name.lower()

        repository_name = re.sub(
            r"[^a-z0-9_-]",
            "_",
            repository_name
        )[:50]

        # Step 3: Create code chunks
        print("\nCreating code chunks...")

        chunks = chunk_repository(
            result["files"]
        )

        if not chunks:
            raise ValueError(
                "No code chunks were created."
            )

        # Step 4: Generate embeddings
        print("\nGenerating embeddings...")

        embedded_chunks = generate_embeddings(
            chunks
        )

        if not embedded_chunks:
            raise ValueError(
                "Unable to generate embeddings."
            )

        # Step 5: Store embeddings in ChromaDB
        print("\nCreating vector database...")

        collection = create_vector_store(
            embedded_chunks,
            repository_name
        )

        if collection is None:
            raise ValueError(
                "Unable to create vector database."
            )

        print("\nRepository indexing completed!")

        return {
            "message": "Repository connected and indexed successfully!",
            "repository_id": repository_name,
            "repository_path": str(repository_path),
            "total_files": result["total_files"],
            "total_chunks": len(chunks),
            "total_embeddings": collection.count()
        }

    except FileExistsError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print("Repository connection error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to connect and index repository. Check the server terminal."
        ) from error


# ==========================================
# 5. CHAT WITH SELECTED REPOSITORY
# ==========================================

@app.post("/api/chat")
def chat(request: ChatRequest):

    question = request.question.strip()
    repository_id = request.repository_id.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if not repository_id:
        raise HTTPException(
            status_code=400,
            detail="Please select a repository."
        )

    try:

        print(
            f"\nSelected repository: {repository_id}"
        )

        result = generate_answer(
            question,
            repository_id=repository_id
        )

        return {
            "question": question,
            "repository_id": repository_id,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except Exception as error:

        print("Chat API error:", error)

        raise HTTPException(
            status_code=500,
            detail="Unable to generate an answer. Check the server logs."
        ) from error


# ==========================================
# 6. SERVE FRONTEND
# ==========================================

if not FRONTEND_DIR.exists():

    raise RuntimeError(
        f"Frontend directory not found: {FRONTEND_DIR}"
    )


app.mount(
    "/",
    StaticFiles(
        directory=str(FRONTEND_DIR),
        html=True
    ),
    name="frontend"
)
