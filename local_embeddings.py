from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings

class LocalEmbeddings(Embeddings):
    def __init__(self):
        self.model = TextEmbedding(
                model_name= "BAAI/bge-small-en-v1.5"
        )


    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.passage_embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        vector = next(self.model.query_embed(text))
        return vector.tolist()