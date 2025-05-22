from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import TextLoader, JSONLoader
from typing import Dict, List, Union
import json
import os
import asyncio
from asgiref.sync import sync_to_async
from django.conf import settings


class EmbeddingService:
    def __init__(self):
        self._setup_folders()
        self.embedder = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en")

    def _setup_folders(self) -> None:
        """Initialize necessary folders for embeddings storage"""
        self.base_folder = os.path.join(settings.BASE_DIR, 'data')
        self.embedding_folder = os.path.join(self.base_folder, 'embeddings')
        self.vector_store = os.path.join(self.base_folder, 'vector_store')

        for folder in [self.base_folder, self.embedding_folder, self.vector_store]:
            if not os.path.exists(folder):
                os.makedirs(folder)

    @sync_to_async
    def _load_document(self, file_path: str) -> List:
        """Load document based on file type"""
        file_extension = os.path.splitext(file_path)[1].lower()

        if file_extension == '.txt':
            loader = TextLoader(file_path)
            return loader.load()
        elif file_extension == '.json':
            loader = JSONLoader(
                file_path=file_path,
                jq_schema='.[]',
                text_content=False
            )
            return loader.load()
        else:
            raise ValueError(f"Unsupported file type: {file_extension}")

    @sync_to_async
    def _create_and_save_embeddings(self, docs: List, vector_path: str) -> None:
        """Create and save FAISS embeddings"""
        try:
            # Debug document content
            # print(f"Number of documents: {len(docs)}")
            # for doc in docs:
            #     print(f"Document content: {doc.page_content[:100]}...")
            #     print(f"Document metadata: {doc.metadata}")

            # Create embeddings and FAISS database
            texts = [doc.page_content for doc in docs]
            embeddings = self.embedder.embed_documents(texts)
            # print(f"Generated {len(embeddings)} embeddings")

            # Create FAISS database
            db = FAISS.from_texts(
                texts=texts,
                embedding=self.embedder,
                metadatas=[doc.metadata for doc in docs]
            )
            # print(f"FAISS index created with {len(texts)} documents")

            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(vector_path), exist_ok=True)

            # Save the vector store
            db.save_local(folder_path=vector_path)
            # print(f"Saved vectors to: {vector_path}")

            return db

        except Exception as e:
            # print(f"Embedding error: {type(e).__name__} - {str(e)}")
            raise Exception(f"Failed to create embeddings: {str(e)}")

    async def process_file(self, file_path: str) -> Dict[str, Union[bool, str, Dict]]:
        """Process a file and create embeddings"""
        try:
            file_name = os.path.basename(file_path)
            vector_path = os.path.join(self.vector_store, f"{file_name}.vector")
            embedding_path = os.path.join(self.embedding_folder, f"{file_name}.json")

            # Load and process document
            docs = await self._load_document(file_path)
            await self._create_and_save_embeddings(docs, vector_path)

            # Save metadata and content separately
            embedding_data = {
                'file_name': file_name,
                'vector_path': vector_path,
                'documents': [
                    {
                        'content': doc.page_content,
                        'metadata': doc.metadata
                    } for doc in docs
                ]
            }

            await sync_to_async(self._save_json)(embedding_path, embedding_data)

            return {
                'success': True,
                'message': 'File processed successfully',
                'data': {
                    'file_name': file_name,
                    'embedding_path': embedding_path
                }
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error processing file: {str(e)}',
                'data': None
            }

    async def process_file_path(self, file_path: str) -> Dict[str, Union[bool, str, Dict]]:
        """Process a file and create embeddings"""
        try:
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'message': f'File not found: {file_path}',
                    'data': None
                }

            file_name = os.path.basename(file_path)
            file_extension = os.path.splitext(file_path)[1].lower()
            vector_path = os.path.join(self.vector_store, f"{file_name}.vector")
            embedding_path = os.path.join(self.embedding_folder, f"{file_name}.json")

            # Read file content based on file type
            if file_extension == '.txt':
                docs = await self._load_document(file_path)
            elif file_extension == '.json':
                docs = await self._load_document(file_path)
            else:
                return {
                    'success': False,
                    'message': f'Unsupported file type: {file_extension}',
                    'data': None
                }

            # Create embeddings
            await self._create_and_save_embeddings(docs, vector_path)

            # Save metadata and embeddings
            embedding_data = {
                'file_name': file_name,
                'vector_path': vector_path,
                'document_count': len(docs),
                'documents': [
                    {
                        'content': doc.page_content,
                        'metadata': doc.metadata
                    } for doc in docs
                ]
            }

            await sync_to_async(self._save_json)(embedding_path, embedding_data)

            return {
                'success': True,
                'message': f'Successfully created embeddings for {file_name}',
                'data': {
                    'file_name': file_name,
                    'embedding_path': embedding_path,
                    'document_count': len(docs)
                }
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error processing file: {str(e)}',
                'data': None
            }

    @staticmethod
    def _save_json(path: str, data: Dict) -> None:
        """Save data to JSON file"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @sync_to_async
    def _perform_similarity_search(self, db: FAISS, query: str, k: int):
        """Perform similarity search using FAISS"""
        return db.similarity_search_with_score(query, k=k)

    async def similarity_search(self, query: str, limit: int = 3) -> Dict[str, Union[bool, str, List]]:
        """Perform similarity search across all embeddings"""
        try:
            if not os.listdir(self.vector_store):
                return {
                    'success': False,
                    'message': 'No embeddings found',
                    'data': None
                }

            all_results = []
            tasks = []

            for filename in os.listdir(self.vector_store):
                if filename.endswith('.vector'):
                    db = FAISS.load_local(
                        os.path.join(self.vector_store, filename),
                        self.embedder
                    )
                    tasks.append(self._perform_similarity_search(db, query, limit))

            search_results = await asyncio.gather(*tasks)

            for results, filename in zip(search_results, os.listdir(self.vector_store)):
                for doc, score in results:
                    all_results.append({
                        'content': doc.page_content,
                        'metadata': doc.metadata,
                        'score': float(score),
                        'file': filename
                    })

            all_results.sort(key=lambda x: x['score'])
            top_results = all_results[:limit]

            return {
                'success': True,
                'message': f'Found {len(top_results)} similar documents',
                'data': top_results
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error in similarity search: {str(e)}',
                'data': None
            }
