from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv
from retrieval import cosine_similarity
from langchain_community.embeddings import FastEmbedEmbeddings
from fastembed import TextEmbedding




load_dotenv()

# embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

embeddings = TextEmbedding(model_name= "BAAI/bge-small-en-v1.5")

sentences = ["The payment API is responding slowly.",
            "Checkout requests have high latency.",
            "I like playing football.",]

# vectors = embeddings.embed_documents(sentences)

vectors = [v.tolist() for v in embeddings.embed(sentences)]


print("Dimensions: ", [len(v) for v in vectors])
print("Similar: ", cosine_similarity(vectors[0], vectors[1]))
print ("Difference: ", cosine_similarity( vectors[0], vectors[2]))