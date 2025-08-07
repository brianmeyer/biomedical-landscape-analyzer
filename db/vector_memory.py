"""Vector database memory management using ChromaDB."""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from uuid import uuid4

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from config.settings import settings
from models.research_models import PubMedResult, ResearchSession
from models.chat_models import ChatMessage

logger = logging.getLogger(__name__)


class VectorMemory:
    """Vector database for persistent memory and semantic search."""
    
    def __init__(self):
        self.client = None
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.collections = {}
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client."""
        try:
            self.client = chromadb.PersistentClient(
                path=settings.chromadb_persist_directory,
                settings=Settings(allow_reset=True, anonymized_telemetry=False)
            )
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    def _get_collection(self, collection_name: str):
        """Get or create a ChromaDB collection."""
        if collection_name not in self.collections:
            try:
                self.collections[collection_name] = self.client.get_or_create_collection(
                    name=collection_name,
                    metadata={"hnsw:space": "cosine"}
                )
            except Exception as e:
                logger.error(f"Failed to get collection {collection_name}: {e}")
                raise
        
        return self.collections[collection_name]
    
    def _generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using sentence transformer."""
        try:
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            return []
    
    async def store_papers(
        self, 
        papers: List[PubMedResult], 
        session_id: str
    ) -> None:
        """Store research papers in vector database."""
        collection = self._get_collection("papers")
        
        documents = []
        embeddings = []
        ids = []
        metadatas = []
        
        for paper in papers:
            # Create searchable text combining title and abstract
            search_text = f"{paper.title}. {paper.abstract or ''}"
            
            # Generate embedding if not already present
            if not paper.embedding:
                paper.embedding = self._generate_embedding(search_text)
            
            documents.append(search_text)
            embeddings.append(paper.embedding)
            ids.append(f"{session_id}_{paper.pmid}")
            
            metadata = {
                "pmid": paper.pmid,
                "session_id": session_id,
                "title": paper.title,
                "journal": paper.journal,
                "publication_date": paper.publication_date or "",
                "authors": json.dumps(paper.authors),
                "mesh_terms": json.dumps(paper.mesh_terms),
                "keywords": json.dumps(paper.keywords),
                "doi": paper.doi or "",
                "relevance_score": paper.relevance_score or 0.0,
                "inclusion_decision": paper.inclusion_decision or False,
                "stored_at": datetime.now().isoformat()
            }
            metadatas.append(metadata)
        
        try:
            collection.add(
                documents=documents,
                embeddings=embeddings,
                ids=ids,
                metadatas=metadatas
            )
            logger.info(f"Stored {len(papers)} papers for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to store papers: {e}")
            raise
    
    async def search_papers(
        self,
        query: str,
        session_id: Optional[str] = None,
        n_results: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search papers using semantic similarity."""
        collection = self._get_collection("papers")
        
        # Generate query embedding
        query_embedding = self._generate_embedding(query)
        
        # Build where clause for filtering
        where_clause = {}
        if session_id:
            where_clause["session_id"] = session_id
        
        if filters:
            where_clause.update(filters)
        
        try:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_clause if where_clause else None,
                include=["metadatas", "documents", "distances"]
            )
            
            papers = []
            for i, metadata in enumerate(results["metadatas"][0]):
                paper = {
                    "pmid": metadata["pmid"],
                    "title": metadata["title"],
                    "journal": metadata["journal"],
                    "publication_date": metadata["publication_date"],
                    "authors": json.loads(metadata["authors"]),
                    "mesh_terms": json.loads(metadata["mesh_terms"]),
                    "keywords": json.loads(metadata["keywords"]),
                    "doi": metadata["doi"],
                    "relevance_score": metadata["relevance_score"],
                    "inclusion_decision": metadata["inclusion_decision"],
                    "similarity_score": 1 - results["distances"][0][i],  # Convert distance to similarity
                    "abstract": results["documents"][0][i].split(". ", 1)[1] if ". " in results["documents"][0][i] else ""
                }
                papers.append(paper)
            
            return papers
            
        except Exception as e:
            logger.error(f"Failed to search papers: {e}")
            return []
    
    async def store_chat_messages(
        self,
        messages: List[ChatMessage],
        session_id: str
    ) -> None:
        """Store chat messages in vector database for conversation history."""
        collection = self._get_collection("chat_messages")
        
        documents = []
        embeddings = []
        ids = []
        metadatas = []
        
        for message in messages:
            # Generate embedding if not present
            if not message.embedding:
                message.embedding = self._generate_embedding(message.content)
            
            documents.append(message.content)
            embeddings.append(message.embedding)
            ids.append(message.id)
            
            metadata = {
                "session_id": session_id,
                "research_session_id": message.session_id,
                "role": message.role.value,
                "agent_type": message.agent_type.value if message.agent_type else "",
                "timestamp": message.timestamp.isoformat(),
                "token_count": message.token_count or 0,
                "context": json.dumps(message.context or {}),
                "references": json.dumps(message.references or [])
            }
            metadatas.append(metadata)
        
        try:
            collection.add(
                documents=documents,
                embeddings=embeddings,
                ids=ids,
                metadatas=metadatas
            )
            logger.info(f"Stored {len(messages)} chat messages for session {session_id}")
        except Exception as e:
            logger.error(f"Failed to store chat messages: {e}")
            raise
    
    async def search_chat_history(
        self,
        query: str,
        session_id: Optional[str] = None,
        n_results: int = 10
    ) -> List[Dict[str, Any]]:
        """Search chat history using semantic similarity."""
        collection = self._get_collection("chat_messages")
        
        query_embedding = self._generate_embedding(query)
        
        where_clause = {}
        if session_id:
            where_clause["research_session_id"] = session_id
        
        try:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where_clause if where_clause else None,
                include=["metadatas", "documents", "distances"]
            )
            
            messages = []
            for i, metadata in enumerate(results["metadatas"][0]):
                message = {
                    "content": results["documents"][0][i],
                    "role": metadata["role"],
                    "agent_type": metadata["agent_type"],
                    "timestamp": metadata["timestamp"],
                    "context": json.loads(metadata["context"]),
                    "references": json.loads(metadata["references"]),
                    "similarity_score": 1 - results["distances"][0][i]
                }
                messages.append(message)
            
            return messages
            
        except Exception as e:
            logger.error(f"Failed to search chat history: {e}")
            return []
    
    async def store_research_session(self, session: ResearchSession) -> None:
        """Store research session metadata."""
        collection = self._get_collection("research_sessions")
        
        # Create searchable description
        search_text = f"{session.title}. {session.description or ''}"
        
        # Add research questions to search text
        for rq in session.research_questions:
            search_text += f" {rq.question} {rq.context or ''}"
        
        embedding = self._generate_embedding(search_text)
        
        metadata = {
            "session_id": session.id,
            "title": session.title,
            "description": session.description or "",
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "created_by": session.created_by or "",
            "status": session.status,
            "total_papers_found": session.total_papers_found,
            "papers_included": session.papers_included,
            "papers_excluded": session.papers_excluded,
            "research_questions": json.dumps([rq.dict() for rq in session.research_questions])
        }
        
        try:
            collection.add(
                documents=[search_text],
                embeddings=[embedding],
                ids=[session.id],
                metadatas=[metadata]
            )
            logger.info(f"Stored research session {session.id}")
        except Exception as e:
            logger.error(f"Failed to store research session: {e}")
            raise
    
    async def search_research_sessions(
        self,
        query: str,
        n_results: int = 10
    ) -> List[Dict[str, Any]]:
        """Search research sessions by content similarity."""
        collection = self._get_collection("research_sessions")
        
        query_embedding = self._generate_embedding(query)
        
        try:
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=["metadatas", "documents", "distances"]
            )
            
            sessions = []
            for i, metadata in enumerate(results["metadatas"][0]):
                session = {
                    "session_id": metadata["session_id"],
                    "title": metadata["title"],
                    "description": metadata["description"],
                    "created_at": metadata["created_at"],
                    "status": metadata["status"],
                    "total_papers_found": metadata["total_papers_found"],
                    "papers_included": metadata["papers_included"],
                    "research_questions": json.loads(metadata["research_questions"]),
                    "similarity_score": 1 - results["distances"][0][i]
                }
                sessions.append(session)
            
            return sessions
            
        except Exception as e:
            logger.error(f"Failed to search research sessions: {e}")
            return []
    
    async def find_similar_papers(
        self,
        paper_pmid: str,
        session_id: Optional[str] = None,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Find papers similar to a given paper."""
        collection = self._get_collection("papers")
        
        # Get the target paper's embedding
        try:
            target_result = collection.get(
                ids=[f"{session_id}_{paper_pmid}"] if session_id else None,
                where={"pmid": paper_pmid} if not session_id else None,
                include=["embeddings"]
            )
            
            if not target_result["embeddings"]:
                logger.warning(f"Paper {paper_pmid} not found in database")
                return []
            
            target_embedding = target_result["embeddings"][0]
            
            # Search for similar papers
            where_clause = {"pmid": {"$ne": paper_pmid}}  # Exclude the target paper itself
            if session_id:
                where_clause["session_id"] = session_id
            
            results = collection.query(
                query_embeddings=[target_embedding],
                n_results=n_results,
                where=where_clause,
                include=["metadatas", "documents", "distances"]
            )
            
            similar_papers = []
            for i, metadata in enumerate(results["metadatas"][0]):
                paper = {
                    "pmid": metadata["pmid"],
                    "title": metadata["title"],
                    "journal": metadata["journal"],
                    "publication_date": metadata["publication_date"],
                    "similarity_score": 1 - results["distances"][0][i]
                }
                similar_papers.append(paper)
            
            return similar_papers
            
        except Exception as e:
            logger.error(f"Failed to find similar papers: {e}")
            return []
    
    async def get_session_papers(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all papers for a specific session."""
        return await self.search_papers(
            query="",  # Empty query to get all
            session_id=session_id,
            n_results=10000  # Large number to get all papers
        )
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about stored data."""
        stats = {}
        
        collection_names = ["papers", "chat_messages", "research_sessions"]
        
        for name in collection_names:
            try:
                collection = self._get_collection(name)
                count = collection.count()
                stats[name] = {"count": count}
            except Exception as e:
                logger.error(f"Failed to get stats for {name}: {e}")
                stats[name] = {"count": 0, "error": str(e)}
        
        return stats