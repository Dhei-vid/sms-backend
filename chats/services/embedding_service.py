import uuid

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import TextLoader, JSONLoader
from typing import Dict, List, Union
import json
import os
import asyncio
from asgiref.sync import sync_to_async
from django.conf import settings
import shutil
import gc


class EmbeddingService:
    def __init__(self):
        # Initialize ChromaDB client with correct settings
        self.client = chromadb.PersistentClient(
            path=".chromadb",
            settings=chromadb.Settings(
                anonymized_telemetry=False,
                is_persistent=True
            )
        )
        self.collection = self.client.get_or_create_collection(
            name="embedded_data",
            metadata={"hnsw:space": "cosine"}
        )
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self._setup_folders()
        self.embedder = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en")
        self._load_embeddings_to_chroma()
        self._embedding_model = None
        self.persist_directory = os.path.join(settings.BASE_DIR, 'chroma_db')
        self.collection_name = 'embedded_data'
        self.db = chromadb.PersistentClient(path=self.persist_directory)

    def _get_embedding_model(self):
        """Lazy load the embedding model only when needed"""
        if self._embedding_model is None:
            try:
                self._embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
            except Exception as e:
                print(f"Error loading embedding model: {str(e)}")
                raise
        return self._embedding_model

    async def _process_file(self, file_path):
        """Process file content into chunks of text"""
        try:
            file_extension = os.path.splitext(file_path)[1].lower()

            if file_extension == '.txt':
                with open(file_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                    # Split content into manageable chunks
                    texts = [content[i:i + 1000] for i in range(0, len(content), 1000)]

            elif file_extension == '.json':
                with open(file_path, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                    if isinstance(data, list):
                        texts = [json.dumps(item) for item in data]
                    else:
                        texts = [json.dumps(data)]

            else:
                raise ValueError(f"Unsupported file type: {file_extension}")

            # Remove empty chunks
            texts = [text.strip() for text in texts if text.strip()]

            return texts

        except Exception as e:
            raise Exception(f"Error processing file {file_path}: {str(e)}")

    async def process_file_path_optimize(self, file_path):
        try:
            # Validate file existence
            if not os.path.exists(file_path):
                return {
                    'success': False,
                    'data': None,
                    'message': f'File not found: {file_path}'
                }

            # Process file content
            texts = await self._process_file(file_path)
            embeddings_result = await self.get_embeddings(texts)

            if not embeddings_result['success']:
                return embeddings_result

            # Continue with existing processing
            collection = self.db.get_or_create_collection(name=self.collection_name)
            collection.add(
                documents=texts,
                embeddings=embeddings_result['data'].tolist(),
                ids=[str(uuid.uuid4()) for _ in texts]
            )

            return {
                'success': True,
                'data': {
                    'file': os.path.basename(file_path),
                    'chunks': len(texts)
                },
                'message': 'File processed successfully'
            }
        except Exception as e:
            return {
                'success': False,
                'data': None,
                'message': f'Error processing file: {str(e)}'
            }

    async def clear_collection(self):
        try:
            # print(f"Clearing collection: {self.collection.name}")
            self.collection.delete(where={})  # Deletes all documents
            # print(f"Collection cleared successfully. {self.collection.name} now has {self.collection.count()} documents.")
            return {
                'success': True,
                'message': 'Collection cleared successfully',
                'data': None
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error clearing collection: {str(e)}',
                'data': None
            }

        # Add this debug code temporarily
        # print("Available documents:")
        # all_results = self.collection.get()
        # for doc, metadata in zip(all_results['documents'], all_results['metadatas']):
        #     print(f"Document: {doc[:100]}...")

    def _setup_folders(self) -> None:
        """Initialize necessary folders for embeddings storage"""
        self.base_folder = os.path.join(settings.BASE_DIR, 'data')
        self.embedding_folder = os.path.join(self.base_folder, 'embeddings')
        self.vector_store = os.path.join(self.base_folder, 'vector_store')

        for folder in [self.base_folder, self.embedding_folder, self.vector_store]:
            if not os.path.exists(folder):
                os.makedirs(folder)

    def _load_embeddings_to_chroma(self):
        embedding_files = os.listdir(self.embedding_folder)
        for file in embedding_files:
            file_path = os.path.join(self.embedding_folder, file)
            with open(file_path) as f:
                data = json.load(f)
                documents = [doc['content'] for doc in data['documents']]
                metadatas = [doc['metadata'] for doc in data['documents']]
                embeddings = self.embedding_model.encode(documents).tolist()

                # Generate unique IDs for documents
                ids = [str(i) for i in range(len(documents))]

                self.collection.add(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                    embeddings=embeddings
                )

    async def delete_chroma_db(self):
        """Delete the ChromaDB directory to remove all cached embeddings"""
        try:
            # Path to ChromaDB directory
            chroma_dir = '.chromadb'

            # Release current ChromaDB resources
            if hasattr(self, 'collection'):
                self.collection = None
            if hasattr(self, 'client'):
                self.client = None

            # Force garbage collection to release file handles
            gc.collect()

            # Add a small delay to ensure resources are released
            await asyncio.sleep(1)

            # Check if directory exists and delete it
            if os.path.exists(chroma_dir):
                shutil.rmtree(chroma_dir, ignore_errors=True)

            # Reinitialize ChromaDB client and collection
            self.client = chromadb.PersistentClient(
                path=".chromadb",
                settings=chromadb.Settings(
                    anonymized_telemetry=False,
                    is_persistent=True
                )
            )
            self.collection = self.client.get_or_create_collection(
                name="embedded_data",
                metadata={"hnsw:space": "cosine"}
            )

            # Load embeddings asynchronously
            await sync_to_async(self._load_embeddings_to_chroma)()

            return {
                'success': True,
                'message': 'ChromaDB directory deleted and reinitialized successfully',
                'data': None
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error deleting ChromaDB directory: {str(e)}',
                'data': None
            }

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

    async def similarity_search(self, query, n_results=1):
        try:
            # Get embeddings for the query
            query_embedding = self.embedding_model.encode(query).tolist()
            # print(f"Query embedding: {query_embedding}")

            # Search the collection
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            # print(f"Results: {results}")

            # Check if results exist and have documents
            if not results or not results.get('documents') or len(results['documents']) == 0:
                # print("No similar documents found")
                return {
                    'success': True,  # Changed to True since this is a valid empty result
                    'message': 'No similar documents found',
                    'data': []  # Return empty list instead of None
                }

            # Safely get the first list of documents
            documents = []
            if results['documents'] and len(results['documents']) > 0:
                for doc, metadata, distance in zip(
                        results['documents'][0],
                        results['metadatas'][0],
                        results['distances'][0]
                ):
                    documents.append({
                        'content': doc,
                        'metadata': metadata,
                        'similarity': 1 - distance
                    })
            # print(f"Documents: {documents}")

            return {
                'success': True,
                'message': 'Search completed successfully',
                'data': documents
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error in similarity search: {str(e)}',
                'data': []  # Return empty list instead of None
            }
