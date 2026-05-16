from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

documents = [
    "KeyError wrong_column not found → use correct column name like df[['id']]",
    "null value error → use df.fillna() to handle missing values",
    "merge error → check column names match on both DataFrames"
]

_model = None
_index = None

def _get_model_and_index():
    global _model, _index
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
        embeddings = _model.encode(documents)
        _index = faiss.IndexFlatL2(len(embeddings[0]))
        _index.add(np.array(embeddings))
    return _model, _index


def retrieve_similar(error_text):
    model, index = _get_model_and_index()
    query_vec = model.encode([error_text])
    distances, indices = index.search(np.array(query_vec), k=1)
    return documents[indices[0][0]]
