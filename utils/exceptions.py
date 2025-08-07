"""Custom exception classes for the biomedical landscape analyzer."""

from typing import Dict, Any, Optional, List
import json


class BiomedicalAnalyzerError(Exception):
    """Base exception class for all application-specific errors."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None
    ):
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        self.session_id = session_id
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary format."""
        return {
            "error_type": self.__class__.__name__,
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details,
            "session_id": self.session_id
        }
    
    def to_json(self) -> str:
        """Convert exception to JSON string."""
        return json.dumps(self.to_dict(), default=str)


# Configuration and Setup Errors
class ConfigurationError(BiomedicalAnalyzerError):
    """Raised when there are configuration issues."""
    pass


class InitializationError(BiomedicalAnalyzerError):
    """Raised when system initialization fails."""
    pass


# API and Service Errors
class APIError(BiomedicalAnalyzerError):
    """Base class for API-related errors."""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.status_code = status_code


class PubMedAPIError(APIError):
    """Raised when PubMed API requests fail."""
    pass


class GroqAPIError(APIError):
    """Raised when Groq API requests fail."""
    pass


class RateLimitError(APIError):
    """Raised when API rate limits are exceeded."""
    
    def __init__(
        self,
        message: str,
        retry_after: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


# Data and Processing Errors
class DataError(BiomedicalAnalyzerError):
    """Base class for data-related errors."""
    pass


class DataValidationError(DataError):
    """Raised when data validation fails."""
    
    def __init__(
        self,
        message: str,
        validation_errors: Optional[List[str]] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.validation_errors = validation_errors or []


class DataExtractionError(DataError):
    """Raised when data extraction fails."""
    
    def __init__(
        self,
        message: str,
        paper_id: Optional[str] = None,
        extraction_fields: Optional[List[str]] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.paper_id = paper_id
        self.extraction_fields = extraction_fields or []


class DataProcessingError(DataError):
    """Raised when data processing operations fail."""
    pass


class InsufficientDataError(DataError):
    """Raised when there's insufficient data for an operation."""
    
    def __init__(
        self,
        message: str,
        required_minimum: Optional[int] = None,
        actual_count: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.required_minimum = required_minimum
        self.actual_count = actual_count


# Search and Retrieval Errors
class SearchError(BiomedicalAnalyzerError):
    """Base class for search-related errors."""
    pass


class SearchQueryError(SearchError):
    """Raised when search queries are invalid or malformed."""
    
    def __init__(
        self,
        message: str,
        query: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.query = query


class SearchTimeoutError(SearchError):
    """Raised when search operations timeout."""
    
    def __init__(
        self,
        message: str,
        timeout_seconds: Optional[float] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.timeout_seconds = timeout_seconds


class NoResultsError(SearchError):
    """Raised when searches return no results."""
    
    def __init__(
        self,
        message: str,
        search_criteria: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.search_criteria = search_criteria or {}


# Analysis and Processing Errors
class AnalysisError(BiomedicalAnalyzerError):
    """Base class for analysis-related errors."""
    pass


class ClusteringError(AnalysisError):
    """Raised when clustering analysis fails."""
    
    def __init__(
        self,
        message: str,
        algorithm: Optional[str] = None,
        data_points: Optional[int] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.algorithm = algorithm
        self.data_points = data_points


class MetaAnalysisError(AnalysisError):
    """Raised when meta-analysis operations fail."""
    
    def __init__(
        self,
        message: str,
        studies_count: Optional[int] = None,
        effect_size_type: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.studies_count = studies_count
        self.effect_size_type = effect_size_type


class StatisticalError(AnalysisError):
    """Raised when statistical calculations fail."""
    pass


class VisualizationError(AnalysisError):
    """Raised when visualization generation fails."""
    
    def __init__(
        self,
        message: str,
        visualization_type: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.visualization_type = visualization_type


# Vector Memory and Embedding Errors
class VectorMemoryError(BiomedicalAnalyzerError):
    """Base class for vector memory errors."""
    pass


class EmbeddingError(VectorMemoryError):
    """Raised when embedding generation or operations fail."""
    
    def __init__(
        self,
        message: str,
        text_content: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.text_content = text_content


class SimilaritySearchError(VectorMemoryError):
    """Raised when similarity search operations fail."""
    
    def __init__(
        self,
        message: str,
        query_vector: Optional[List[float]] = None,
        collection_name: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.query_vector = query_vector
        self.collection_name = collection_name


# Session Management Errors
class SessionError(BiomedicalAnalyzerError):
    """Base class for session-related errors."""
    pass


class SessionNotFoundError(SessionError):
    """Raised when a session cannot be found."""
    
    def __init__(
        self,
        message: str = "Session not found",
        session_id: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, session_id=session_id, **kwargs)


class SessionExpiredError(SessionError):
    """Raised when a session has expired."""
    
    def __init__(
        self,
        message: str = "Session has expired",
        expiry_time: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.expiry_time = expiry_time


class SessionConflictError(SessionError):
    """Raised when there are session conflicts."""
    pass


# Agent and Orchestration Errors
class AgentError(BiomedicalAnalyzerError):
    """Base class for agent-related errors."""
    pass


class AgentCommunicationError(AgentError):
    """Raised when agent communication fails."""
    
    def __init__(
        self,
        message: str,
        agent_type: Optional[str] = None,
        target_agent: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.agent_type = agent_type
        self.target_agent = target_agent


class AgentTimeoutError(AgentError):
    """Raised when agent operations timeout."""
    
    def __init__(
        self,
        message: str,
        agent_type: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.agent_type = agent_type
        self.timeout_seconds = timeout_seconds


class WorkflowError(AgentError):
    """Raised when workflow orchestration fails."""
    
    def __init__(
        self,
        message: str,
        current_stage: Optional[str] = None,
        target_stage: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.current_stage = current_stage
        self.target_stage = target_stage


# Export and File Errors
class ExportError(BiomedicalAnalyzerError):
    """Base class for export-related errors."""
    pass


class FileFormatError(ExportError):
    """Raised when file format operations fail."""
    
    def __init__(
        self,
        message: str,
        file_format: Optional[str] = None,
        file_path: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.file_format = file_format
        self.file_path = file_path


class FileAccessError(ExportError):
    """Raised when file access operations fail."""
    
    def __init__(
        self,
        message: str,
        file_path: Optional[str] = None,
        operation: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.file_path = file_path
        self.operation = operation


# Authentication and Authorization Errors
class AuthError(BiomedicalAnalyzerError):
    """Base class for authentication/authorization errors."""
    pass


class AuthenticationError(AuthError):
    """Raised when authentication fails."""
    pass


class AuthorizationError(AuthError):
    """Raised when authorization fails."""
    
    def __init__(
        self,
        message: str,
        required_permission: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ):
        super().__init__(message, **kwargs)
        self.required_permission = required_permission
        self.user_id = user_id


# Utility Functions for Exception Handling
def handle_api_error(func):
    """Decorator to handle and convert API errors."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if "rate limit" in str(e).lower():
                raise RateLimitError(f"Rate limit exceeded: {e}")
            elif "timeout" in str(e).lower():
                raise SearchTimeoutError(f"Request timed out: {e}")
            elif "unauthorized" in str(e).lower():
                raise AuthenticationError(f"Authentication failed: {e}")
            else:
                raise APIError(f"API error: {e}")
    
    return wrapper


def handle_data_error(func):
    """Decorator to handle and convert data errors."""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            raise DataValidationError(f"Data validation failed: {e}")
        except KeyError as e:
            raise DataError(f"Missing required data field: {e}")
        except TypeError as e:
            raise DataError(f"Data type error: {e}")
        except Exception as e:
            raise DataProcessingError(f"Data processing failed: {e}")
    
    return wrapper


class ExceptionReporter:
    """Utility class for reporting and tracking exceptions."""
    
    def __init__(self, logger=None):
        self.logger = logger
        self.exception_counts = {}
    
    def report_exception(
        self,
        exception: BiomedicalAnalyzerError,
        context: Optional[Dict[str, Any]] = None
    ):
        """Report an exception with context."""
        exc_type = type(exception).__name__
        
        # Track exception counts
        self.exception_counts[exc_type] = self.exception_counts.get(exc_type, 0) + 1
        
        # Log the exception
        if self.logger:
            self.logger.error(
                f"Exception reported: {exc_type}",
                extra={
                    "exception_data": exception.to_dict(),
                    "context": context or {},
                    "occurrence_count": self.exception_counts[exc_type]
                }
            )
    
    def get_exception_stats(self) -> Dict[str, int]:
        """Get statistics about reported exceptions."""
        return self.exception_counts.copy()


# Global exception reporter instance
exception_reporter = ExceptionReporter()


def create_error_response(
    exception: BiomedicalAnalyzerError,
    include_details: bool = False
) -> Dict[str, Any]:
    """Create standardized error response dictionary."""
    response = {
        "error": True,
        "error_type": type(exception).__name__,
        "error_code": exception.error_code,
        "message": exception.message,
        "session_id": exception.session_id
    }
    
    if include_details and exception.details:
        response["details"] = exception.details
    
    return response


def is_retryable_error(exception: Exception) -> bool:
    """Check if an exception represents a retryable error."""
    retryable_types = (
        RateLimitError,
        SearchTimeoutError,
        APIError,
        VectorMemoryError
    )
    
    return isinstance(exception, retryable_types)


def get_retry_delay(exception: Exception) -> float:
    """Get appropriate retry delay for an exception."""
    if isinstance(exception, RateLimitError) and exception.retry_after:
        return float(exception.retry_after)
    elif isinstance(exception, SearchTimeoutError):
        return 5.0  # 5 second delay for timeouts
    elif isinstance(exception, APIError):
        return 2.0  # 2 second delay for API errors
    else:
        return 1.0  # Default 1 second delay