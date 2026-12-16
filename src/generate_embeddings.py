
import chromadb
from chromadb.utils import embedding_functions

EMBEDDING_MODEL = "all-MiniLM-L6-v2"   # efficient, works well for short paragraphs
COLLECTION_NAME = "average_times"
DB_PATH = "./chroma_db"               
TOP_K = 3                              


_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name=EMBEDDING_MODEL
)

def get_chunks():
    """Load chunks from reference document, return a list of chunks"""
    # chunks separated by "\n\n"
    with open("../data_preprocessing/atus_activity_reference.txt", "r", encoding="utf-8") as f:
        reference_doc = f.read()

    return reference_doc.split("\n\n")
    

def get_collection():
    """Open the existing ChromaDB collection"""
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_collection(name=COLLECTION_NAME, embedding_function=_ef)


def build_index():
    """build the ChromaDB collection, embed all-MiniLM-L6-v2."""
    chunks = get_chunks()
    client = chromadb.PersistentClient(path=DB_PATH)
    
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass 
    collection = client.create_collection(name=COLLECTION_NAME, embedding_function=_ef, metadata={"hnsw:space": "cosine"}) 

    # create embeddings for each chunk
    collection.add(
        ids=[f"chunk_{i}" for i in range(len(chunks))],
        documents=[c for c in chunks]
    )

    print(f"Indexed {len(chunks)} chunks into collection '{COLLECTION_NAME}'")


def retrieve(query, top_k=TOP_K, collection = None):
    """Given a query, retrieve the top_k most relevant chunks and their sources"""
    if collection is None:
        collection = get_collection()

    results = collection.query(query_texts=[query], n_results=top_k)

    return results


if __name__ == "__main__":
    # testing with example query
    build_index()
    collection = get_collection()

    query = "What is the average time people spend sleeping in hours?"
    print(f"\nQuery: {query}\n")

    results = retrieve(query, collection=collection)
    for i in range(len(results['ids'][0])):
        print("=" * 50)
        print(f"Result {i+1}: (distance: {results['distances'][0][i]:.3f})")
        print("-" * 50)
        print(results["documents"][0][i])
        print()