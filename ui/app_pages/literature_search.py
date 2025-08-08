"""Literature search page."""

import streamlit as st
import requests
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List, Optional

def show_page():
    """Show the literature search page."""
    st.header("🔍 Literature Search")
    
    # Check for refined requirements from the research session
    check_refined_requirements()
    
    # Search interface
    show_search_interface()
    
    st.divider()
    
    # Search results and management
    if st.session_state.papers:
        show_search_results()
    else:
        st.info("No papers found yet. Use the search interface above to find relevant literature.")
    
    st.divider()
    
    # Search history
    show_search_history()


def check_refined_requirements():
    """Check if there are refined requirements and offer to auto-populate search."""
    if st.session_state.research_session_data:
        context = st.session_state.research_session_data.get('context', {})
        refined_requirements = context.get('refined_requirements')
        refinement_completed = context.get('refinement_completed', False)
        
        if refinement_completed and refined_requirements:
            st.success("✨ **Refined research requirements detected!** Your interactive refinement process has prepared optimized search parameters.")
            
            col1, col2 = st.columns([3, 1])
            with col1:
                with st.expander("🔍 View Refined Requirements", expanded=False):
                    st.markdown(refined_requirements)
            
            with col2:
                if st.button("🚀 Auto-populate Search", use_container_width=True, type="primary"):
                    populate_search_from_requirements(refined_requirements)
                    st.rerun()
            
            st.divider()


def show_search_interface():
    """Show the search interface."""
    st.markdown("### Search Configuration")
    
    # Get existing requirements for context
    existing_req = {}
    if st.session_state.research_session_data:
        context = st.session_state.research_session_data.get('context', {})
        existing_req = context.get('research_requirements', {})
    
    with st.form("search_form"):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Keywords
            keywords_input = st.text_area(
                "Keywords (one per line)",
                value=get_auto_populated_value("keywords"),
                placeholder="Enter search keywords, one per line\nExample:\ndiabetes\ninsulin therapy\nglycemic control",
                height=100,
                help="Basic search terms related to your research topic"
            )
            
            # MeSH terms
            mesh_terms_input = st.text_area(
                "MeSH Terms (optional)",
                value=get_auto_populated_value("mesh_terms"),
                placeholder="Enter MeSH terms, one per line\nExample:\nDiabetes Mellitus, Type 2\nInsulin\nBlood Glucose",
                height=80,
                help="Medical Subject Headings for more precise searching"
            )
        
        with col2:
            # Search filters
            st.markdown("##### Filters")
            
            auto_study_types = []
            if hasattr(st.session_state, 'auto_search_params') and st.session_state.auto_search_params.get('study_types'):
                auto_study_types = st.session_state.auto_search_params['study_types']
            
            study_types = st.multiselect(
                "Study Types",
                ["clinical_trial", "review", "meta_analysis", "case_study", "observational", "experimental"],
                default=auto_study_types if auto_study_types else ["clinical_trial", "review"],
                help="Limit search to specific study types"
            )
            
            max_results = st.slider(
                "Maximum Results",
                min_value=50,
                max_value=2000,
                value=500,
                step=50,
                help="Maximum number of papers to retrieve"
            )
            
            # Date range
            col2a, col2b = st.columns(2)
            with col2a:
                date_from = st.text_input("From Year", value="2020", placeholder="2020")
            with col2b:
                date_to = st.text_input("To Year", value="2024", placeholder="2024")
        
        # Advanced options
        with st.expander("Advanced Options"):
            authors_input = st.text_input(
                "Authors (comma-separated)",
                placeholder="Smith JA, Johnson B",
                help="Limit search to specific authors"
            )
            
            journals_input = st.text_input(
                "Journals (comma-separated)",
                placeholder="Nature, Science, Cell",
                help="Limit search to specific journals"
            )
            
            languages = st.multiselect(
                "Languages",
                ["english", "spanish", "french", "german", "italian"],
                default=["english"]
            )
        
        # Submit button
        submitted = st.form_submit_button("🔍 Execute Search", use_container_width=True, type="primary")
        
        if submitted:
            execute_search({
                "keywords": [k.strip() for k in keywords_input.split('\n') if k.strip()],
                "mesh_terms": [m.strip() for m in mesh_terms_input.split('\n') if m.strip()],
                "authors": [a.strip() for a in authors_input.split(',') if a.strip()],
                "journals": [j.strip() for j in journals_input.split(',') if j.strip()],
                "study_types": study_types,
                "date_range": {"from": date_from, "to": date_to} if date_from and date_to else None,
                "language": languages,
                "max_results": max_results
            })
    
    # Quick search suggestions
    if existing_req.get('research_question'):
        st.markdown("### Quick Search Suggestions")
        if st.button("🚀 Auto-generate search from research question"):
            generate_search_suggestions(existing_req['research_question'])


def execute_search(search_params: Dict[str, Any]):
    """Execute a literature search."""
    if not search_params.get('keywords') and not search_params.get('mesh_terms'):
        st.error("Please provide at least some keywords or MeSH terms.")
        return
    
    try:
        api_base_url = "http://localhost:8000"
        
        with st.spinner("Executing search... This may take a few minutes."):
            response = requests.post(
                f"{api_base_url}/api/search/search/{st.session_state.session_id}",
                json=search_params
            )
        
        if response.status_code == 200:
            result = response.json()
            
            st.success(f"✅ Search completed! Found {result['total_results']} papers in {result.get('execution_time', 0):.2f} seconds")
            
            # Update session state
            if result['papers']:
                st.session_state.papers = result['papers']
            
            # Show search summary
            with st.expander("Search Summary", expanded=True):
                st.write(f"**Query:** {result['query_string']}")
                st.write(f"**Results:** {result['total_results']} papers")
                st.write(f"**Execution Time:** {result.get('execution_time', 0):.2f} seconds")
                
                criteria = result.get('search_criteria', {})
                if criteria.get('study_types'):
                    st.write(f"**Study Types:** {', '.join(criteria['study_types'])}")
                if criteria.get('date_range'):
                    dr = criteria['date_range']
                    st.write(f"**Date Range:** {dr.get('from', 'Any')} - {dr.get('to', 'Any')}")
            
            st.rerun()
        
        else:
            st.error(f"Search failed: {response.text}")
    
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error executing search: {e}")


def show_search_results():
    """Show search results with filtering and management options."""
    st.markdown(f"### Search Results ({len(st.session_state.papers)} papers)")
    
    # Results management toolbar
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        # Filter by inclusion status
        inclusion_filter = st.selectbox(
            "Filter by Status",
            ["All", "Included", "Excluded", "Pending"],
            key="inclusion_filter"
        )
    
    with col2:
        # Sort options
        sort_by = st.selectbox(
            "Sort by",
            ["Relevance", "Date", "Title", "Journal"],
            key="sort_by"
        )
    
    with col3:
        # View options
        view_mode = st.selectbox(
            "View Mode",
            ["Table", "Cards", "Detailed"],
            key="view_mode"
        )
    
    with col4:
        show_abstracts = st.checkbox("Show Abstracts", key="show_abstracts")
    
    with col5:
        if st.button("📊 Analyze Results"):
            st.session_state.current_page = "Landscape Analysis"
            st.rerun()
    
    # Filter papers based on selection
    filtered_papers = filter_papers(st.session_state.papers, inclusion_filter)
    
    if not filtered_papers:
        st.info(f"No papers match the filter '{inclusion_filter}'")
        return
    
    # Display papers based on view mode
    if view_mode == "Table":
        show_papers_table(filtered_papers, show_abstracts)
    elif view_mode == "Cards":
        show_papers_cards(filtered_papers, show_abstracts)
    else:  # Detailed
        show_papers_detailed(filtered_papers)
    
    # Bulk actions
    st.markdown("### Bulk Actions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("✅ Mark All Included", use_container_width=True):
            bulk_update_papers(filtered_papers, "include")
    
    with col2:
        if st.button("❌ Mark All Excluded", use_container_width=True):
            bulk_update_papers(filtered_papers, "exclude")
    
    with col3:
        if st.button("🔄 Reset All Status", use_container_width=True):
            bulk_update_papers(filtered_papers, "pending")


def filter_papers(papers: List[Dict[str, Any]], filter_type: str) -> List[Dict[str, Any]]:
    """Filter papers based on inclusion status."""
    if filter_type == "All":
        return papers
    elif filter_type == "Included":
        return [p for p in papers if p.get('inclusion_decision') == True]
    elif filter_type == "Excluded":
        return [p for p in papers if p.get('inclusion_decision') == False]
    else:  # Pending
        return [p for p in papers if p.get('inclusion_decision') is None]


def show_papers_table(papers: List[Dict[str, Any]], show_abstracts: bool):
    """Show papers in table format."""
    # Prepare data for table
    table_data = []
    
    for paper in papers:
        row = {
            "PMID": paper.get('pmid', ''),
            "Title": paper.get('title', ''),
            "Journal": paper.get('journal', ''),
            "Year": extract_year(paper.get('publication_date', '')),
            "Authors": format_authors(paper.get('authors', [])),
            "Status": format_status(paper.get('inclusion_decision'))
        }
        
        if show_abstracts:
            row["Abstract"] = paper.get('abstract', '')[:200] + "..." if paper.get('abstract') else ""
        
        table_data.append(row)
    
    if table_data:
        df = pd.DataFrame(table_data)
        
        # Make table interactive
        selected_rows = st.data_editor(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["Pending", "Included", "Excluded"],
                    required=True
                )
            }
        )


def show_papers_cards(papers: List[Dict[str, Any]], show_abstracts: bool):
    """Show papers in card format."""
    for i, paper in enumerate(papers):
        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])
            
            with col1:
                st.markdown(f"**{paper.get('title', 'No Title')}**")
                
                authors = format_authors(paper.get('authors', []))
                journal = paper.get('journal', 'Unknown Journal')
                year = extract_year(paper.get('publication_date', ''))
                
                st.caption(f"{authors} | {journal} | {year}")
                
                if show_abstracts and paper.get('abstract'):
                    abstract = paper['abstract']
                    if len(abstract) > 300:
                        abstract = abstract[:300] + "..."
                    st.write(abstract)
            
            with col2:
                current_status = paper.get('inclusion_decision')
                if current_status is True:
                    status_text = "Included"
                elif current_status is False:
                    status_text = "Excluded"
                else:
                    status_text = "Pending"
                
                st.write(f"**Status:** {status_text}")
                st.write(f"**PMID:** {paper.get('pmid', 'Unknown')}")
            
            with col3:
                # Action buttons
                pmid = paper.get('pmid', '')
                
                if st.button("✅", key=f"include_{i}", help="Include paper"):
                    update_paper_status(pmid, "include")
                
                if st.button("❌", key=f"exclude_{i}", help="Exclude paper"):
                    update_paper_status(pmid, "exclude")
                
                if st.button("🔍", key=f"details_{i}", help="View details"):
                    show_paper_details(paper)
            
            st.divider()


def show_papers_detailed(papers: List[Dict[str, Any]]):
    """Show papers in detailed format."""
    for paper in papers:
        with st.expander(f"📄 {paper.get('title', 'No Title')}"):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown("##### Paper Information")
                st.write(f"**PMID:** {paper.get('pmid', 'Unknown')}")
                st.write(f"**Journal:** {paper.get('journal', 'Unknown')}")
                st.write(f"**Publication Date:** {paper.get('publication_date', 'Unknown')}")
                
                authors = paper.get('authors', [])
                if authors:
                    st.write(f"**Authors:** {', '.join(authors[:5])}")
                    if len(authors) > 5:
                        st.caption(f"... and {len(authors) - 5} more authors")
                
                if paper.get('doi'):
                    st.write(f"**DOI:** {paper['doi']}")
                
                if paper.get('abstract'):
                    st.markdown("##### Abstract")
                    st.write(paper['abstract'])
                
                if paper.get('keywords'):
                    st.markdown("##### Keywords")
                    st.write(", ".join(paper['keywords']))
            
            with col2:
                st.markdown("##### Actions")
                
                current_status = paper.get('inclusion_decision')
                pmid = paper.get('pmid', '')
                
                if st.button("✅ Include", key=f"include_detail_{pmid}"):
                    update_paper_status(pmid, "include")
                
                if st.button("❌ Exclude", key=f"exclude_detail_{pmid}"):
                    update_paper_status(pmid, "exclude")
                
                if st.button("🔄 Reset", key=f"reset_detail_{pmid}"):
                    update_paper_status(pmid, "pending")
                
                st.markdown("##### Current Status")
                if current_status is True:
                    st.success("✅ Included")
                elif current_status is False:
                    st.error("❌ Excluded")
                else:
                    st.info("⏳ Pending")
                
                # Relevance score if available
                if paper.get('relevance_score') is not None:
                    st.metric("Relevance Score", f"{paper['relevance_score']:.2f}")


def show_search_history():
    """Show search history."""
    st.markdown("### Search History")
    
    try:
        api_base_url = "http://localhost:8000"
        
        response = requests.get(f"{api_base_url}/api/search/sessions/{st.session_state.session_id}/searches?limit=10")
        
        if response.status_code == 200:
            history = response.json()
            searches = history.get('searches', [])
            
            if not searches:
                st.info("No previous searches found.")
                return
            
            for i, search in enumerate(searches):
                with st.expander(f"Search {i+1}: {search.get('query', 'Unknown query')[:50]}..."):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write(f"**Query:** {search.get('query', 'Unknown')}")
                        st.write(f"**Results:** {search.get('results_count', 0)} papers")
                        st.write(f"**Executed:** {search.get('executed_at', 'Unknown')}")
                        
                        if search.get('execution_time'):
                            st.write(f"**Duration:** {search['execution_time']:.2f} seconds")
                        
                        criteria = search.get('criteria', {})
                        if criteria:
                            st.markdown("**Search Criteria:**")
                            if criteria.get('study_types'):
                                st.write(f"- Study Types: {', '.join(criteria['study_types'])}")
                            if criteria.get('date_range'):
                                dr = criteria['date_range']
                                st.write(f"- Date Range: {dr.get('from', 'Any')} - {dr.get('to', 'Any')}")
                    
                    with col2:
                        if st.button("🔄 Repeat Search", key=f"repeat_{i}"):
                            # Would implement search repetition
                            st.info("Search repetition would be implemented here")
        
        else:
            st.info("Could not load search history.")
    
    except Exception as e:
        st.error(f"Error loading search history: {e}")


def update_paper_status(pmid: str, status: str):
    """Update the inclusion status of a paper."""
    try:
        api_base_url = "http://localhost:8000"
        
        decision = "include" if status == "include" else "exclude" if status == "exclude" else "pending"
        
        response = requests.post(
            f"{api_base_url}/api/search/sessions/{st.session_state.session_id}/papers/{pmid}/screening?decision={decision}"
        )
        
        if response.status_code == 200:
            # Update local state
            for paper in st.session_state.papers:
                if paper.get('pmid') == pmid:
                    if status == "include":
                        paper['inclusion_decision'] = True
                    elif status == "exclude":
                        paper['inclusion_decision'] = False
                    else:
                        paper['inclusion_decision'] = None
                    break
            
            st.rerun()
        else:
            st.error("Failed to update paper status")
    
    except Exception as e:
        st.error(f"Error updating paper status: {e}")


def bulk_update_papers(papers: List[Dict[str, Any]], status: str):
    """Update status for multiple papers."""
    if not papers:
        return
    
    with st.spinner(f"Updating {len(papers)} papers..."):
        for paper in papers:
            pmid = paper.get('pmid')
            if pmid:
                update_paper_status(pmid, status)


def generate_search_suggestions(research_question: str):
    """Generate search suggestions based on research question."""
    try:
        api_base_url = "http://localhost:8000"
        
        response = requests.get(
            f"{api_base_url}/api/search/search-suggestions",
            params={"research_question": research_question}
        )
        
        if response.status_code == 200:
            suggestions = response.json()
            
            with st.expander("🤖 Auto-generated Search Suggestions", expanded=True):
                st.markdown("Based on your research question, here are suggested search terms:")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if suggestions.get('suggested_keywords'):
                        st.markdown("**Keywords:**")
                        for keyword in suggestions['suggested_keywords']:
                            st.write(f"• {keyword}")
                
                with col2:
                    if suggestions.get('suggested_mesh_terms'):
                        st.markdown("**MeSH Terms:**")
                        for mesh_term in suggestions['suggested_mesh_terms']:
                            st.write(f"• {mesh_term}")
                
                if st.button("📋 Use These Suggestions"):
                    # Would populate the search form
                    st.info("Search form population would be implemented here")
    
    except Exception as e:
        st.error(f"Error generating suggestions: {e}")


def show_paper_details(paper: Dict[str, Any]):
    """Show detailed information for a specific paper."""
    st.markdown("### Paper Details")
    st.json(paper)


def format_authors(authors: List[str]) -> str:
    """Format author list for display."""
    if not authors:
        return "Unknown Authors"
    
    if len(authors) <= 3:
        return ", ".join(authors)
    else:
        return f"{', '.join(authors[:3])}, et al."


def format_status(status: Optional[bool]) -> str:
    """Format inclusion status for display."""
    if status is True:
        return "Included"
    elif status is False:
        return "Excluded"
    else:
        return "Pending"


def extract_year(date_string: str) -> str:
    """Extract year from publication date string."""
    if not date_string:
        return "Unknown"
    
    # Try to extract year from various date formats
    import re
    year_match = re.search(r'\b(19|20)\d{2}\b', date_string)
    return year_match.group() if year_match else "Unknown"


def populate_search_from_requirements(refined_requirements: str):
    """Parse refined requirements and auto-populate search parameters."""
    try:
        # Make API call to extract search parameters from requirements text
        api_base_url = "http://localhost:8000"
        
        response = requests.post(
            f"{api_base_url}/api/search/extract-search-parameters",
            json={
                "session_id": st.session_state.session_id,
                "refined_requirements": refined_requirements
            }
        )
        
        if response.status_code == 200:
            search_params = response.json()
            
            # Store extracted parameters in session state for form population
            st.session_state.auto_search_params = search_params
            
            # Show confirmation and execute search
            with st.container():
                st.success("🎉 Search parameters automatically extracted from your refined requirements!")
                
                col1, col2 = st.columns([3, 1])
                with col1:
                    with st.expander("📋 Extracted Search Parameters", expanded=True):
                        if search_params.get('keywords'):
                            st.markdown("**Keywords:**")
                            st.write("• " + "\n• ".join(search_params['keywords']))
                        
                        if search_params.get('mesh_terms'):
                            st.markdown("**MeSH Terms:**")
                            st.write("• " + "\n• ".join(search_params['mesh_terms']))
                        
                        if search_params.get('study_types'):
                            st.markdown(f"**Study Types:** {', '.join(search_params['study_types'])}")
                        
                        if search_params.get('inclusion_criteria'):
                            st.markdown("**Inclusion Criteria:**")
                            for criterion in search_params['inclusion_criteria']:
                                st.write(f"• {criterion}")
                
                with col2:
                    if st.button("🚀 Execute Auto-Search", use_container_width=True, type="primary"):
                        st.info("Executing optimized search based on your refined requirements...")
                        execute_search(search_params)
                        
                    if st.button("✏️ Review & Edit", use_container_width=True):
                        st.info("Scroll down to review and modify the search parameters before executing.")
        else:
            st.error("Failed to extract search parameters from requirements.")
            
    except requests.exceptions.ConnectionError:
        st.error("Could not connect to the API. Please make sure the FastAPI server is running.")
    except Exception as e:
        st.error(f"Error auto-populating search parameters: {e}")


def get_auto_populated_value(field_name: str, default_value: str = "") -> str:
    """Get auto-populated value for a form field."""
    if hasattr(st.session_state, 'auto_search_params'):
        params = st.session_state.auto_search_params
        if field_name in params and params[field_name]:
            if isinstance(params[field_name], list):
                return "\n".join(params[field_name])
            return str(params[field_name])
    return default_value