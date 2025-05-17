import os
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import TextLoader, JSONLoader
from django.conf import settings
import uuid


class EmbeddingService:
    def __init__(self):
        self.embedder = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        self.vector_store_path = os.path.join(settings.BASE_DIR, 'data', 'vector_store')
        os.makedirs(self.vector_store_path, exist_ok=True)
        self.similarity_threshold = 0.3
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )

    def process_file(self, file_path):
        try:
            if file_path.endswith('.txt'):
                loader = TextLoader(file_path)
            elif file_path.endswith('.json'):
                loader = JSONLoader(
                    file_path=file_path,
                    jq_schema='.',
                    text_content=False
                )
            else:
                return {
                    'success': False,
                    'message': 'Unsupported file type',
                    'data': None
                }

            documents = loader.load()
            docs = self.text_splitter.split_documents(documents)
            store_name = f"{uuid.uuid4().hex}"
            vector_store = FAISS.from_documents(docs, self.embedder)
            save_path = os.path.join(self.vector_store_path, store_name)
            vector_store.save_local(save_path)

            return {
                'success': True,
                'message': 'File processed successfully',
                'data': {
                    'store_name': store_name,
                    'original_file': os.path.basename(file_path),
                    'document_count': len(docs)
                }
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error processing file {file_path}: {str(e)}',
                'data': None
            }

    def similarity_search(self, query, k=3):
        if not query.strip():
            return {
                'success': False,
                'message': 'Query cannot be empty',
                'data': None
            }

        try:
            results = []
            for store_name in os.listdir(self.vector_store_path):
                try:
                    store_path = os.path.join(self.vector_store_path, store_name)
                    vector_store = FAISS.load_local(store_path, self.embedder)
                    docs = vector_store.similarity_search_with_score(query, k=k)

                    for doc, score in docs:
                        if score >= self.similarity_threshold:
                            results.append({
                                'content': doc.page_content,
                                'score': score,
                                'source': store_name
                            })
                except Exception as e:
                    print(f"Error loading vector store {store_name}: {str(e)}")
                    continue

            results.sort(key=lambda x: x['score'], reverse=True)
            return {
                'success': True,
                'message': f'Found {len(results)} relevant documents',
                'data': results[:k]
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error in similarity search: {str(e)}',
                'data': None
            }
