from langchain_chroma import Chroma
from local_embeddings import LocalEmbeddings

embeddings = LocalEmbeddings()

store = Chroma(
            collection_name= "incidentiq_semantic_lab",
            embedding_function= embeddings,
)

store.add_texts(
        texts=[
            "The payment API is responding slowly.",
            "Checkout requests have high latency.",
            "I like playing football.",
        ],
        ids=["payment", "checkout", "football"],
        metadatas=[
                {"source": "payment"},
                {"source": "checkout"},
                {"source": "football"}
        ],
)


results = store.similarity_search_with_score("Why is the checkout taking so long?", k =3)


for document, distance in results: 
    print(document.metadata["source"], document.page_content, distance)