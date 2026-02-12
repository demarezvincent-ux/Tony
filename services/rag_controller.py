"""
Tony RAG Controller — Technician Manual Search Orchestrator
Coordinates Intelligence Engine, Hybrid Search, Reranker, and Semantic Cache.
"""

import asyncio
import logging
import re
from typing import List, Tuple, Optional

from supabase import Client

from services.search_service import SearchIntelligence, SearchParams
from services.ranker_service import ResultReranker, rerank_with_huggingface
from services.web_search import cached_web_search, format_web_results_as_context
from services.agentic.cache import SemanticCache, is_cache_available

logger = logging.getLogger(__name__)


def sanitize_fts_query(query: str) -> str:
    """
    Sanitize search string for Postgres to_tsquery.
    Removes special characters that cause syntax errors.
    """
    sanitized = re.sub(r"['\"\\(\\)\\[\\]:&!|<>*]", " ", query)
    terms = [t.strip() for t in sanitized.split() if len(t.strip()) > 2]
    return " | ".join(terms[:10]) if terms else ""


def diversify_by_source(candidates: List[dict], max_per_source: int = 5) -> List[dict]:
    """
    Limit the number of chunks per source document to ensure result diversity.
    Prevents a single manual's chunks from dominating all results.
    """
    if not candidates:
        return []

    source_groups = {}
    for doc in candidates:
        metadata = doc.get("metadata", {})
        filename = metadata.get("filename", "unknown")
        if filename not in source_groups:
            source_groups[filename] = []
        source_groups[filename].append(doc)

    source_counts = {fn: len(docs) for fn, docs in source_groups.items()}
    logger.info(f"Diversifier: {len(source_groups)} sources in {len(candidates)} candidates: {source_counts}")

    diversified = []
    for filename, docs in source_groups.items():
        sorted_docs = sorted(docs, key=lambda x: x.get("similarity", 0), reverse=True)
        diversified.extend(sorted_docs[:max_per_source])

    diversified.sort(key=lambda x: x.get("similarity", 0), reverse=True)
    logger.info(f"Diversifier: {len(candidates)} -> {len(diversified)} from {len(source_groups)} sources")
    return diversified


async def get_context_with_strategy(
    raw_query: str,
    company_id: str,
    supabase: Client,
    groq_api_key: str,
    get_embeddings_fn,
    hf_api_key: Optional[str] = None,
    match_count: int = 200,
    top_k: int = 10,
    use_cache: bool = True
) -> Tuple[str, List[str]]:
    """
    Main RAG orchestrator for Tony.
    Searches technician manuals using hybrid search (vector + FTS).
    Returns (context_string, list_of_source_filenames).
    """

    # =========================================================================
    # STEP 0: Check Semantic Cache
    # =========================================================================
    cache = None
    query_embedding = None

    if use_cache:
        try:
            if is_cache_available(supabase):
                cache = SemanticCache(supabase)
                vectors = get_embeddings_fn([raw_query])
                if vectors and vectors[0]:
                    query_embedding = vectors[0]
                    cached = cache.get_cached_response(query_embedding, company_id)
                    if cached:
                        logger.info("Tony RAG: CACHE HIT")
                        return cached
        except Exception as e:
            logger.debug(f"Cache check failed (non-critical): {e}")

    # =========================================================================
    # STEP 1: Intelligence Engine — Query Analysis
    # =========================================================================
    try:
        intelligence = SearchIntelligence(groq_api_key, timeout=2.0)
        search_params = await intelligence.analyze_query(raw_query)

        corrected_query = search_params.corrected_natural_query
        fts_string = search_params.fts_search_string

        logger.info(f"Tony RAG: corrected='{corrected_query[:50]}...', fts='{fts_string}'")

    except Exception as e:
        logger.warning(f"Tony RAG: Intelligence Engine failed ({e}), using raw query")
        corrected_query = raw_query
        fts_string = raw_query.strip().lower()

    # =========================================================================
    # STEP 2: Generate Embeddings on Corrected Query
    # =========================================================================
    try:
        vectors = get_embeddings_fn([corrected_query])
        if not vectors or not vectors[0]:
            logger.warning("Tony RAG: embedding generation failed")
            return "", []
        query_embedding = vectors[0]
    except Exception as e:
        logger.error(f"Tony RAG: embedding error ({e})")
        return "", []

    # =========================================================================
    # STEP 3: Hybrid Search (Vector + FTS)
    # =========================================================================
    try:
        rpc_params = {
            "query_embedding": query_embedding,
            "text_search_query": fts_string,
            "match_threshold": 0.05,
            "match_count": 300,
            "company_id_filter": company_id
        }

        try:
            result = supabase.rpc("match_documents_hybrid", rpc_params).execute()
        except Exception:
            fallback_params = {
                "query_embedding": query_embedding,
                "query_text": fts_string,
                "match_threshold": 0.05,
                "match_count": 300,
                "filter_company_id": company_id
            }
            result = supabase.rpc("match_documents_hybrid", fallback_params).execute()

        candidates = result.data if result.data else []
        logger.info(f"Tony RAG: retrieved {len(candidates)} candidates")

    except Exception as e:
        logger.error(f"Tony RAG: database search failed ({e})")
        return "", []

    if not candidates:
        return "", []

    # =========================================================================
    # STEP 4: Diversify and Rerank
    # =========================================================================
    diversified_candidates = diversify_by_source(candidates, max_per_source=5)

    try:
        if hf_api_key:
            reranked_docs = rerank_with_huggingface(
                query=corrected_query,
                docs=diversified_candidates,
                hf_api_key=hf_api_key,
                top_k=min(top_k * 2, len(diversified_candidates))
            )
        else:
            reranker = ResultReranker()
            reranked_docs = reranker.rerank_docs(
                query=corrected_query,
                docs=diversified_candidates,
                top_k=min(top_k * 2, len(diversified_candidates))
            )
    except Exception as e:
        logger.warning(f"Tony RAG: reranking failed ({e}), using raw order")
        reranked_docs = diversified_candidates[:top_k]

    # Post-rerank diversification
    final_docs = []
    source_count = {}
    MAX_PER_SOURCE = 2

    for doc in reranked_docs:
        filename = doc.get("metadata", {}).get("filename", "Unknown")
        if source_count.get(filename, 0) < MAX_PER_SOURCE:
            final_docs.append(doc)
            source_count[filename] = source_count.get(filename, 0) + 1
            if len(final_docs) >= top_k:
                break

    for doc in reranked_docs:
        if len(final_docs) >= top_k:
            break
        if doc not in final_docs:
            final_docs.append(doc)

    reranked_docs = final_docs

    # =========================================================================
    # STEP 5: Build Context String and Extract Sources
    # =========================================================================
    context_parts = []
    sources = []

    for doc in reranked_docs:
        content = doc.get("content", "")
        metadata = doc.get("metadata", {})
        filename = metadata.get("filename", "Unknown")

        context_parts.append(f"-- SOURCE: {filename} --\n{content}")

        if filename not in sources:
            sources.append(filename)

    context_str = "\n\n".join(context_parts)

    # =========================================================================
    # STEP 6: Form / Document Discovery
    # =========================================================================
    try:
        forms = await get_relevant_forms(raw_query, corrected_query, context_str, company_id, supabase)
        if forms:
            form_section = "\n\n=== RELATED DOCUMENTS (Secure Downloads) ===\n"
            for f in forms:
                form_section += f"- [{f['filename']}]({f['url']}) (Expires in 1h)\n"
            context_str += form_section
            logger.info(f"Tony RAG: Added {len(forms)} document links to context")
    except Exception as e:
        logger.warning(f"Document discovery failed (non-critical): {e}")

    logger.info(f"Tony RAG: returning {len(reranked_docs)} docs from {len(sources)} sources")
    return context_str, sources


async def get_relevant_forms(raw_query: str, corrected_query: str, context: str, company_id: str, supabase: Client) -> List[dict]:
    """
    Discover relevant documents for download.
    Searches for manuals matching query keywords and generates signed URLs.
    """
    import re

    triggers = [
        "manual", "guide", "diagram", "schematic", "spec", "specification",
        "datasheet", "instruction", "procedure", "checklist", "form",
        "template", "drawing", "wiring", "parts", "catalog",
        "handleiding", "schema", "tekening", "onderdelen",
    ]
    text_to_check = (raw_query + " " + corrected_query + " " + context).lower()

    triggered_words = [t for t in triggers if t in text_to_check]
    if not triggered_words:
        return []

    stops = {
        "what", "is", "the", "how", "to", "can", "i", "do", "for", "a", "an",
        "of", "in", "on", "my", "you", "me", "we", "they", "with", "this",
        "that", "are", "was", "were", "have", "has", "will", "would", "get",
        "please", "want", "need", "there", "here", "where", "why", "when",
    }

    combined_query = raw_query + " " + corrected_query
    query_words = [w for w in combined_query.lower().split() if w.isalnum() and len(w) > 2 and w not in stops]

    if not query_words:
        return []

    found_forms = []

    try:
        res = supabase.table("documents").select("filename").eq("company_id", company_id).eq("is_active", True).execute()
        all_files = [d['filename'] for d in res.data]

        candidates = []
        for fname in all_files:
            fname_lower = fname.lower()
            matching_words = [w for w in query_words if w in fname_lower]
            if matching_words:
                candidates.append(fname)
        candidates = candidates[:3]

        for fname in candidates:
            try:
                safe_company_id = re.sub(r'[^\w\-]', '_', company_id)
                path = f"{safe_company_id}/{fname}"
                url_res = supabase.storage.from_("documents").create_signed_url(path, 3600)

                signed_url = None
                if hasattr(url_res, 'data') and url_res.data:
                    data = url_res.data
                    if isinstance(data, dict):
                        signed_url = data.get("signedUrl") or data.get("signedURL") or data.get("signed_url")
                    elif isinstance(data, str) and data.startswith("http"):
                        signed_url = data

                if not signed_url and isinstance(url_res, dict):
                    signed_url = url_res.get("signedURL") or url_res.get("signedUrl") or url_res.get("signed_url")

                if not signed_url and isinstance(url_res, str) and url_res.startswith("http"):
                    signed_url = url_res

                if signed_url:
                    separator = "&" if "?" in signed_url else "?"
                    download_url = f"{signed_url}{separator}download={fname}"
                    found_forms.append({"filename": fname, "url": download_url})

            except Exception as e:
                logger.warning(f"Document discovery: Failed to sign URL for {fname}: {e}")

    except Exception as e:
        logger.error(f"Document discovery: Database query failed: {e}")

    return found_forms
