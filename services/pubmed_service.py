"""PubMed API service for literature search and retrieval."""

import asyncio
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any, Tuple
from xml.etree import ElementTree as ET

import httpx
from Bio import Entrez

from config.settings import settings
from models.research_models import PubMedResult, SearchCriteria, StudyType
from .rate_limiter import rate_limiter

logger = logging.getLogger(__name__)


class PubMedService:
    """Service for interacting with PubMed/NCBI E-utilities API."""
    
    def __init__(self):
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        self.tool_name = "biomedical-landscape-analyzer"
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Configure Entrez
        Entrez.email = settings.ncbi_email or "user@example.com"
        Entrez.api_key = settings.ncbi_api_key
        Entrez.tool = self.tool_name
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def build_query_string(self, criteria: SearchCriteria) -> str:
        """Build PubMed query string from search criteria."""
        query_parts = []
        
        # Keywords and MeSH terms
        if criteria.keywords:
            keyword_query = " OR ".join([f'"{kw}"' for kw in criteria.keywords])
            query_parts.append(f"({keyword_query})")
        
        if criteria.mesh_terms:
            mesh_query = " OR ".join([f'"{mesh}"[MeSH Terms]' for mesh in criteria.mesh_terms])
            query_parts.append(f"({mesh_query})")
        
        # Authors
        if criteria.authors:
            author_query = " OR ".join([f'"{auth}"[Author]' for auth in criteria.authors])
            query_parts.append(f"({author_query})")
        
        # Journals
        if criteria.journals:
            journal_query = " OR ".join([f'"{journal}"[Journal]' for journal in criteria.journals])
            query_parts.append(f"({journal_query})")
        
        # Study types
        if criteria.study_types and StudyType.ALL not in criteria.study_types:
            type_filters = []
            for study_type in criteria.study_types:
                if study_type == StudyType.CLINICAL_TRIAL:
                    type_filters.append('"clinical trial"[Publication Type]')
                elif study_type == StudyType.REVIEW:
                    type_filters.append('"review"[Publication Type]')
                elif study_type == StudyType.META_ANALYSIS:
                    type_filters.append('"meta-analysis"[Publication Type]')
            
            if type_filters:
                type_query = " OR ".join(type_filters)
                query_parts.append(f"({type_query})")
        
        # Date range
        if criteria.date_range:
            date_from = criteria.date_range.get("from", "1900")
            date_to = criteria.date_range.get("to", str(datetime.now().year))
            query_parts.append(f'("{date_from}"[Date - Publication] : "{date_to}"[Date - Publication])')
        
        # Language
        if criteria.language and "english" not in [lang.lower() for lang in criteria.language]:
            lang_query = " OR ".join([f'"{lang}"[Language]' for lang in criteria.language])
            query_parts.append(f"({lang_query})")
        
        # Combine with AND
        return " AND ".join(query_parts) if query_parts else ""
    
    async def search_pubmed(
        self, 
        query: str, 
        max_results: int = 1000,
        retstart: int = 0
    ) -> Tuple[List[str], int]:
        """Search PubMed and return PMIDs and total count."""
        await rate_limiter.acquire("pubmed")
        
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": min(max_results, 10000),  # API limit
            "retstart": retstart,
            "retmode": "xml",
            "usehistory": "y"
        }
        
        try:
            response = await self.client.get(
                f"{self.base_url}esearch.fcgi",
                params=params
            )
            response.raise_for_status()
            
            # Parse XML response
            root = ET.fromstring(response.content)
            
            # Extract PMIDs
            pmids = [id_elem.text for id_elem in root.findall(".//Id")]
            
            # Extract total count
            count_elem = root.find(".//Count")
            total_count = int(count_elem.text) if count_elem is not None else 0
            
            logger.info(f"Found {total_count} articles, retrieved {len(pmids)} PMIDs")
            return pmids, total_count
            
        except Exception as e:
            logger.error(f"PubMed search error: {e}")
            raise
    
    async def fetch_article_details(self, pmids: List[str]) -> List[PubMedResult]:
        """Fetch detailed information for a list of PMIDs."""
        if not pmids:
            return []
        
        # Process in batches to respect API limits
        batch_size = 200
        results = []
        
        for i in range(0, len(pmids), batch_size):
            batch_pmids = pmids[i:i + batch_size]
            await rate_limiter.acquire("pubmed")
            
            try:
                batch_results = await self._fetch_batch_details(batch_pmids)
                results.extend(batch_results)
                
                # Small delay between batches
                if i + batch_size < len(pmids):
                    await asyncio.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"Error fetching batch {i}-{i+batch_size}: {e}")
                continue
        
        return results
    
    async def _fetch_batch_details(self, pmids: List[str]) -> List[PubMedResult]:
        """Fetch details for a batch of PMIDs."""
        pmid_str = ",".join(pmids)
        
        params = {
            "db": "pubmed",
            "id": pmid_str,
            "retmode": "xml",
            "rettype": "abstract"
        }
        
        response = await self.client.get(
            f"{self.base_url}efetch.fcgi",
            params=params
        )
        response.raise_for_status()
        
        return self._parse_pubmed_xml(response.content)
    
    def _parse_pubmed_xml(self, xml_content: bytes) -> List[PubMedResult]:
        """Parse PubMed XML response into PubMedResult objects."""
        results = []
        root = ET.fromstring(xml_content)
        
        for article in root.findall(".//PubmedArticle"):
            try:
                result = self._parse_single_article(article)
                if result:
                    results.append(result)
            except Exception as e:
                logger.warning(f"Error parsing article: {e}")
                continue
        
        return results
    
    def _parse_single_article(self, article_elem: ET.Element) -> Optional[PubMedResult]:
        """Parse a single article element into PubMedResult."""
        # Extract PMID
        pmid_elem = article_elem.find(".//PMID")
        if pmid_elem is None:
            return None
        pmid = pmid_elem.text
        
        # Extract title
        title_elem = article_elem.find(".//ArticleTitle")
        title = title_elem.text if title_elem is not None else ""
        
        # Extract abstract
        abstract_parts = article_elem.findall(".//AbstractText")
        abstract = ""
        if abstract_parts:
            abstract = " ".join([part.text or "" for part in abstract_parts])
        
        # Extract authors
        authors = []
        for author_elem in article_elem.findall(".//Author"):
            lastname = author_elem.find("LastName")
            forename = author_elem.find("ForeName")
            if lastname is not None:
                author_name = lastname.text or ""
                if forename is not None:
                    author_name = f"{forename.text} {author_name}"
                authors.append(author_name)
        
        # Extract journal
        journal_elem = article_elem.find(".//Journal/Title")
        journal = journal_elem.text if journal_elem is not None else ""
        
        # Extract publication date
        pub_date_elem = article_elem.find(".//PubDate")
        pub_date = ""
        if pub_date_elem is not None:
            year_elem = pub_date_elem.find("Year")
            month_elem = pub_date_elem.find("Month")
            if year_elem is not None:
                pub_date = year_elem.text
                if month_elem is not None:
                    pub_date = f"{month_elem.text} {pub_date}"
        
        # Extract DOI
        doi = None
        for id_elem in article_elem.findall(".//ArticleId"):
            if id_elem.get("IdType") == "doi":
                doi = id_elem.text
                break
        
        # Extract PMC ID
        pmc_id = None
        for id_elem in article_elem.findall(".//ArticleId"):
            if id_elem.get("IdType") == "pmc":
                pmc_id = id_elem.text
                break
        
        # Extract MeSH terms
        mesh_terms = []
        for mesh_elem in article_elem.findall(".//MeshHeading/DescriptorName"):
            if mesh_elem.text:
                mesh_terms.append(mesh_elem.text)
        
        # Extract keywords
        keywords = []
        for keyword_elem in article_elem.findall(".//Keyword"):
            if keyword_elem.text:
                keywords.append(keyword_elem.text)
        
        return PubMedResult(
            pmid=pmid,
            title=title,
            abstract=abstract,
            authors=authors,
            journal=journal,
            publication_date=pub_date,
            doi=doi,
            pmc_id=pmc_id,
            mesh_terms=mesh_terms,
            keywords=keywords,
            full_text_available=bool(pmc_id),
            full_text_url=f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmc_id}/" if pmc_id else None
        )
    
    async def get_full_text_if_available(self, pmc_id: str) -> Optional[str]:
        """Retrieve full text from PMC if available."""
        if not pmc_id:
            return None
        
        await rate_limiter.acquire("ncbi")
        
        try:
            params = {
                "db": "pmc",
                "id": pmc_id,
                "retmode": "xml"
            }
            
            response = await self.client.get(
                f"{self.base_url}efetch.fcgi",
                params=params
            )
            response.raise_for_status()
            
            # Parse XML and extract body text
            root = ET.fromstring(response.content)
            
            # Extract text from body sections
            body_texts = []
            for text_elem in root.findall(".//body//p"):
                if text_elem.text:
                    body_texts.append(text_elem.text)
            
            return " ".join(body_texts) if body_texts else None
            
        except Exception as e:
            logger.warning(f"Could not retrieve full text for {pmc_id}: {e}")
            return None
    
    async def search_and_fetch(
        self, 
        criteria: SearchCriteria, 
        fetch_full_text: bool = False
    ) -> Tuple[List[PubMedResult], str]:
        """Perform complete search and fetch operation."""
        # Build query
        query = self.build_query_string(criteria)
        logger.info(f"Executing PubMed search: {query}")
        
        # Search for PMIDs
        pmids, total_count = await self.search_pubmed(
            query, 
            max_results=criteria.max_results
        )
        
        if not pmids:
            logger.info("No articles found")
            return [], query
        
        # Fetch article details
        results = await self.fetch_article_details(pmids)
        
        # Fetch full text if requested
        if fetch_full_text:
            for result in results:
                if result.pmc_id:
                    full_text = await self.get_full_text_if_available(result.pmc_id)
                    # Store full text in extracted_data for now
                    if full_text:
                        result.extracted_data = {"full_text": full_text}
        
        logger.info(f"Retrieved details for {len(results)} articles")
        return results, query