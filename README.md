# Biomedical Landscape Analyzer

A sophisticated multi-agent system for automated biomedical literature analysis with PubMed integration, AI-powered research guidance, and a stunning glassmorphic dark mode UI.

## 🎯 Overview

This system implements a complete biomedical research analysis pipeline using specialized AI agents, each focused on different aspects of the systematic review process. Features a modern React frontend with Apple-inspired design and a powerful FastAPI backend.

## 🏗️ Architecture

```
┌─────────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   React Frontend    │◄──►│   FastAPI API    │◄──►│  AI Agents      │
│                     │    │                  │    │                 │
│ • Glassmorphic UI   │    │ • REST API       │    │ • Requirements  │
│ • Dark Mode         │    │ • WebSockets     │    │ • PubMed Search │
│ • Step Wizards      │    │ • Session Mgmt   │    │ • Landscape     │
│ • Live Chat         │    │ • CORS/Proxy     │    │ • Data Process  │
│ • TypeScript        │    │ • Auth Ready     │    │ • Orchestrator  │
└─────────────────────┘    └──────────────────┘    └─────────────────┘
         │                           │                       │
         │                           ▼                       │
         │                 ┌──────────────────┐             │
         │                 │   Data Layer     │◄────────────┘
         │                 │                  │
         │                 │ • ChromaDB       │
         │                 │ • Vector Memory  │
         │                 │ • Chat History   │
         └─────────────────│ • Session Store  │
                           └──────────────────┘
```

## ✨ New Features

### 🎨 Modern Glassmorphic UI
- **Dark Mode by Default**: Apple-inspired frosted glass design
- **Smooth Animations**: Framer Motion transitions throughout
- **Responsive**: Perfect on desktop, tablet, and mobile
- **Minimal & Clean**: Focus on content, not clutter

### 🚀 Tech Stack
**Frontend:**
- React 18 + TypeScript
- Vite (lightning-fast builds)
- TailwindCSS (utility-first styling)
- Framer Motion (smooth animations)
- React Query (smart data fetching)
- Zustand (lightweight state)

**Backend:**
- FastAPI (Python async API)
- ChromaDB (vector storage)
- Groq API (fast LLM inference)
- PubMed E-utilities

### 🎯 Simplified Workflow
1. **Welcome Screen** - Beautiful landing with quick start
2. **Research Wizard** - Step-by-step PICO setup
3. **Smart Search** - Auto-suggested keywords from requirements
4. **Results Manager** - Include/exclude papers with one click
5. **Floating Chat** - Get help anytime with AI assistant

## 🤖 Specialized Agents

### 1. Expert Advisory System
- **Interactive Requirements Refinement**: AI-powered expert guidance for research planning
- **Intelligent Input Forms**: Comprehensive PICO/PECO framework collection with contextual help
- **Real-time Recommendations**: Expert-level suggestions based on systematic review best practices
- **Conversational Refinement**: Natural dialogue for iteratively improving research parameters
- **Smart Acceptance Detection**: Recognizes user agreement and automatically finalizes requirements

### 2. PubMed Search Agent  
- Executes complex PubMed searches via E-utilities API
- Manages search results and handles large datasets
- Optimizes queries based on initial results
- Tracks search history and provides analytics

### 3. Landscape Analysis Agent
- Performs semantic clustering of research papers
- Identifies research gaps and emerging trends
- Conducts citation network analysis
- Generates landscape visualizations

### 4. Data Processing Agent
- Extracts structured data using LLM analysis
- Performs statistical meta-analysis
- Assesses study quality and bias
- Generates comprehensive reports

### 5. Orchestrator Agent
- Coordinates workflow between specialized agents
- Manages task delegation and progress tracking
- Provides unified conversational interface
- Synthesizes results across agents

## 🚀 Quick Start

### Prerequisites

- **Python 3.9+** (for backend)
- **Node.js 18+** (for frontend)
- **Groq API key** (required)
- **NCBI API key** (optional, for higher PubMed rate limits)

### Installation

#### 1. Backend Setup

```bash
# Clone repository
git clone <repository-url>
cd biomedical-landscape-analyzer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Configure environment
cp .env.template .env
# Edit .env with your GROQ_API_KEY

# Initialize
python main.py create-env    # Create data directories
python main.py health        # Check system health
```

#### 2. Frontend Setup

```bash
# In a new terminal
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

#### 3. Run Everything

**Option A: Separate Terminals (Recommended for Development)**
```bash
# Terminal 1: Backend
python main.py run api

# Terminal 2: Frontend
cd frontend && npm run dev
```

**Option B: Production Build**
```bash
# Build frontend
cd frontend && npm run build

# Serve frontend with backend
python main.py run
```

### Access the Application

- **Frontend UI**: http://localhost:3000 (dev) or http://localhost:8501 (production)
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Required
GROQ_API_KEY=your_groq_api_key_here

# Optional (for higher PubMed rate limits)
NCBI_API_KEY=your_ncbi_api_key_here  
NCBI_EMAIL=your_email@example.com

# Database
CHROMADB_PERSIST_DIRECTORY=./data/chromadb

# Application Settings
LOG_LEVEL=INFO
MAX_CONCURRENT_REQUESTS=5
PUBMED_REQUEST_DELAY=0.34

# Server Configuration
STREAMLIT_SERVER_PORT=8501
FASTAPI_HOST=0.0.0.0
FASTAPI_PORT=8000
```

### Groq API Setup

1. Sign up at [groq.com](https://groq.com)
2. Generate an API key
3. Add to your `.env` file

### Optional: NCBI API Key

For higher PubMed rate limits (10 requests/second vs 3):

1. Register at [NCBI](https://www.ncbi.nlm.nih.gov/account/)
2. Generate API key in your account settings
3. Add to `.env` file

## 📚 Usage Guide

### 1. Research Session Setup

#### Using Expert Advisory System (Recommended)
```python
# Start new research session
session = await research_api.create_session(
    title="COVID-19 Treatment Efficacy",
    description="Systematic review of COVID-19 treatments"
)

# Use interactive input form with expert guidance
initial_input = {
    "research_question": "Are antiviral medications effective for treating COVID-19?",
    "population": "Adults with COVID-19",
    "intervention": "Antiviral medications",
    "outcome": "Mortality and recovery time",
    "additional_context": "Focus on hospitalized patients, exclude pregnant women"
}

# Get expert analysis and recommendations
refinement_result = await research_api.start_refinement(
    session_id=session.id,
    **initial_input
)

# Interactive refinement conversation
response = await research_api.continue_refinement(
    session_id=session.id,
    user_response="I agree with your recommendations"
)
```

#### Direct PICO Definition (Alternative)
```python
# Define research question using PICO framework directly
research_question = {
    "population": "Adults with COVID-19",
    "intervention": "Antiviral medications", 
    "comparison": "Standard care or placebo",
    "outcome": "Mortality and recovery time"
}
```

### 2. Literature Search

```python
# Build search criteria
criteria = SearchCriteria(
    keywords=["COVID-19", "antiviral", "treatment"],
    mesh_terms=["COVID-19 Drug Treatment", "Antiviral Agents"],
    study_types=[StudyType.CLINICAL_TRIAL, StudyType.REVIEW],
    date_range={"from": "2020", "to": "2024"},
    max_results=1000
)

# Execute search
results = await pubmed_api.search(criteria, session_id)
```

### 3. Analysis Pipeline

```python
# Landscape analysis
landscape = await analysis_api.analyze_landscape(
    session_id=session_id,
    analysis_type="comprehensive"
)

# Data extraction
extraction_schema = [
    {"name": "sample_size", "type": "number", "required": True},
    {"name": "intervention_type", "type": "string", "required": True},
    {"name": "primary_outcome", "type": "string", "required": True}
]

extracted_data = await processing_api.extract_data(
    session_id=session_id,
    schema=extraction_schema
)

# Generate report
report = await processing_api.generate_report(
    session_id=session_id,
    format="comprehensive",
    include_visualizations=True
)
```

### 4. Interactive Web Interface

The Streamlit UI provides:

- **Expert Advisory Interface**: 
  - Comprehensive research input forms with PICO elements
  - Real-time expert recommendations and guidance
  - Interactive refinement conversations
  - Smart acceptance detection and requirement finalization
- **Research Setup**: Define questions and criteria (manual alternative)
- **Search Interface**: Build and execute PubMed queries
- **Results Browser**: Review and filter papers
- **Analysis Dashboard**: Visualizations and insights
- **Chat Interface**: Conversational interaction with agents

## 🔌 API Endpoints

### Core Endpoints

```
# Research Sessions & Expert Advisory
POST   /api/research/sessions                    # Create session
GET    /api/research/sessions/{id}               # Get session
PUT    /api/research/sessions/{id}               # Update session
DELETE /api/research/sessions/{id}               # Delete session
POST   /api/research/sessions/{id}/refine-requirements  # Start/continue expert refinement
POST   /api/research/sessions/{id}/finalize-requirements # Finalize requirements

# Literature Search  
POST   /api/search/pubmed              # Execute search
GET    /api/search/results/{session}   # Get results
POST   /api/search/refine              # Refine search

# Analysis
POST   /api/analysis/landscape         # Landscape analysis
POST   /api/analysis/clustering        # Cluster papers
POST   /api/analysis/trends           # Trend analysis
POST   /api/analysis/gaps             # Identify gaps

# Data Processing
POST   /api/processing/extract        # Extract data
POST   /api/processing/analyze        # Statistical analysis
POST   /api/processing/report         # Generate report
GET    /api/processing/export/{format} # Export results

# Chat & Orchestration
POST   /api/chat/message              # Send message
GET    /api/chat/history/{session}    # Get history
WS     /api/chat/stream               # Real-time chat
```

### WebSocket Events

```javascript
// Real-time updates
ws.on('search_progress', (data) => {
    console.log(`Search progress: ${data.completed}/${data.total}`);
});

ws.on('analysis_complete', (data) => {
    console.log('Analysis finished:', data.results);
});

ws.on('agent_response', (data) => {
    console.log(`${data.agent}: ${data.message}`);
});
```

## 📊 Data Export Formats

The system supports multiple export formats:

### JSON Export
```json
{
  "session": {...},
  "search_results": [...],
  "analysis": {
    "landscape": {...},
    "clusters": [...],
    "trends": [...]
  },
  "extracted_data": [...],
  "metadata": {...}
}
```

### CSV Export
- Individual datasets as separate CSV files
- Combined summary CSV with key metrics
- Compatible with statistical analysis tools

### PDF Report
- Executive summary
- Methodology description  
- Key findings and visualizations
- Appendices with detailed results

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=./ --cov-report=html

# Run specific test suites
pytest tests/test_agents.py
pytest tests/test_api.py
pytest tests/test_services.py
```

## 🐳 Docker Deployment

```bash
# Build image
docker build -t biomedical-analyzer .

# Run with docker-compose
docker-compose up -d

# Scale services
docker-compose up --scale api=3 --scale ui=2
```

## 🔧 Development

### Project Structure

```
biomedical-landscape-analyzer/
├── frontend/           # 🎨 React + TypeScript Frontend
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API client
│   │   ├── store/           # State management
│   │   ├── types/           # TypeScript definitions
│   │   └── styles/          # Tailwind + custom CSS
│   ├── package.json
│   └── vite.config.ts
│
├── agents/             # 🤖 AI Agent Implementations
├── api/                # 🔌 FastAPI Backend & Routes
├── config/             # ⚙️ Configuration Management
├── db/                 # 💾 ChromaDB Vector Database
├── models/             # 📋 Pydantic Data Models
├── services/           # 🔗 External Service Integrations
├── ui/                 # 📦 Legacy Streamlit UI (deprecated)
├── utils/              # 🛠️ Utilities and Helpers
├── data/               # 💿 Data Storage (runtime)
├── logs/               # 📝 Application Logs
├── exports/            # 📤 Generated Reports
└── main.py             # 🚀 Application Entry Point
```

**Note**: The legacy Streamlit UI (`ui/`) is deprecated. Use the new React frontend (`frontend/`) for the best experience.

### Adding New Agents

1. **Inherit from BaseAgent:**
   ```python
   from agents.base_agent import BaseAgent
   
   class MyCustomAgent(BaseAgent):
       def __init__(self, groq_service, chat_memory):
           super().__init__(
               agent_type=AgentType.CUSTOM,
               groq_service=groq_service,
               chat_memory=chat_memory,
               system_prompt="Custom agent prompt..."
           )
   ```

2. **Implement required methods:**
   ```python
   async def _generate_response(self, context, session_id, context=None):
       # Agent-specific logic here
       return response
   
   async def get_capabilities(self):
       return ["capability1", "capability2"]
   ```

3. **Register with orchestrator:**
   ```python
   orchestrator.register_agent("custom", MyCustomAgent(...))
   ```

### Adding New Data Sources

1. **Create service class:**
   ```python
   class NewDataService:
       async def search(self, query):
           # Implement search logic
           pass
   ```

2. **Add data models:**
   ```python
   class NewDataResult(BaseModel):
       # Define result structure
       pass
   ```

3. **Integrate with agents:**
   ```python
   # Add to relevant agents
   results = await new_data_service.search(query)
   ```

## 🚨 Troubleshooting

### Common Issues

**ChromaDB initialization fails:**
```bash
# Ensure data directory exists
mkdir -p data/chromadb
chmod 755 data/chromadb
```

**PubMed rate limiting:**
```bash
# Reduce request frequency in .env
PUBMED_REQUEST_DELAY=0.5
```

**Out of memory during large searches:**
```bash
# Reduce batch sizes
MAX_CONCURRENT_REQUESTS=2
```

**Groq API errors:**
- Check API key validity
- Monitor rate limits
- Verify network connectivity

### Debugging

Enable debug logging:
```bash
LOG_LEVEL=DEBUG python main.py run
```

Check system health:
```bash
python main.py health
```

View logs:
```bash
tail -f logs/application.log
```

## 📈 Performance Optimization

### Vector Database
- Use appropriate embedding models for your domain
- Regularly clean up old sessions
- Monitor storage usage

### API Performance
- Enable response caching
- Use connection pooling
- Monitor request/response times

### Search Optimization
- Use specific MeSH terms
- Limit date ranges when possible
- Batch large operations

## 🔐 Security Considerations

- API keys stored in environment variables
- Input validation on all endpoints
- Rate limiting on external APIs
- Session isolation
- Data encryption at rest (optional)

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with Groq's lightning-fast LLM inference
- PubMed E-utilities for literature access
- ChromaDB for vector storage
- FastAPI and Streamlit for web interfaces
- BioPython for biomedical data processing

## 📞 Support

For issues and questions:
- GitHub Issues: [Create an issue](../../issues)
- Documentation: [Wiki](../../wiki)
- Email: support@biomedical-analyzer.com

---

**Built for researchers, by researchers. Happy analyzing! 🧬📊**