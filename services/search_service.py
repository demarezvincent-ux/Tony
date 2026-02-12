"""
Search Intelligence Engine for Tony
LLM-powered query analysis for typo correction, synonym expansion, and language detection.
Optimized for technical/equipment queries.
"""

import asyncio
import logging
from typing import Optional

import requests
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)


class SearchParams(BaseModel):
    """Structured output from the Intelligence Engine."""
    corrected_natural_query: str = Field(
        description="Corrected, natural language query for vector embedding"
    )
    fts_search_string: str = Field(
        description="Pipe-delimited search terms for full-text search"
    )


class SearchIntelligence:
    """
    LLM-powered query analyzer for technician queries.
    Fixes typos, expands technical abbreviations, generates multilingual synonyms.
    """

    SYSTEM_PROMPT = """You are a Technical Search Optimization Engine for equipment manuals and repair documentation.

Your task: Transform technician queries into optimal search parameters.

RULES:
1. FIX typos and expand abbreviations (e.g., "PSI" -> "pounds per square inch")
2. Generate multilingual synonyms (EN, NL, FR, DE) relevant to technical contexts
3. Include COMPOUND words in ALL forms:
   - "airfilter" AND "air filter" AND "luchtfilter"
   - "oilpump" AND "oil pump" AND "oliepomp"
4. Include common technical synonyms and related terms
5. Use pipe (|) separator for FTS terms

EXAMPLES:

Input: "motor maakt raar geluid"
Output JSON:
{
  "corrected_natural_query": "Engine is making a strange noise",
  "fts_search_string": "motor | engine | geluid | noise | sound | bruit | vibration | trilling | raar | strange | abnormal"
}

Input: "how to replace brake pads"
Output JSON:
{
  "corrected_natural_query": "How to replace brake pads",
  "fts_search_string": "brake | pads | remblokken | plaquettes frein | replace | vervangen | remplacer | brakes | rem | frein | discs | schijven"
}

Input: "error code E04"
Output JSON:
{
  "corrected_natural_query": "What does error code E04 mean?",
  "fts_search_string": "error | code | E04 | fout | foutcode | erreur | fault | storing | troubleshoot | diagnose"
}

IMPORTANT: Output ONLY valid JSON, no markdown or explanation."""

    def __init__(self, groq_api_key: str, timeout: float = 2.0):
        self.api_key = groq_api_key
        self.timeout = timeout
        self.model = "llama-3.1-8b-instant"
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"

    async def analyze_query(self, raw_query: str) -> SearchParams:
        """Analyze a raw user query and return structured search parameters."""
        if not raw_query or not isinstance(raw_query, str):
            return self._fallback_params(str(raw_query) if raw_query else "")

        if len(raw_query) > 1000:
            raw_query = raw_query[:1000]

        normalized = raw_query.strip()
        if not normalized:
            return self._fallback_params(raw_query)

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, self._call_groq_sync, normalized)
            return result
        except asyncio.TimeoutError:
            return self._fallback_params(raw_query)
        except Exception as e:
            logger.warning(f"Intelligence Engine: error ({e}), using fallback")
            return self._fallback_params(raw_query)

    def _call_groq_sync(self, query: str) -> SearchParams:
        """Synchronous Groq API call."""
        try:
            response = requests.post(
                self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": self.SYSTEM_PROMPT},
                        {"role": "user", "content": query}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 200,
                    "response_format": {"type": "json_object"}
                },
                timeout=self.timeout
            )

            if response.status_code == 200:
                data = response.json()
                content = data["choices"][0]["message"]["content"]

                import json
                parsed = json.loads(content)
                params = SearchParams(**parsed)

                expanded_terms = self._expand_compound_words(params.fts_search_string)
                params = SearchParams(
                    corrected_natural_query=params.corrected_natural_query,
                    fts_search_string=expanded_terms
                )
                return params

            elif response.status_code == 429:
                return self._fallback_params(query)
            else:
                return self._fallback_params(query)

        except requests.Timeout:
            return self._fallback_params(query)
        except (ValidationError, KeyError, ValueError) as e:
            logger.warning(f"Intelligence Engine: parse error ({e})")
            return self._fallback_params(query)
        except Exception as e:
            logger.warning(f"Intelligence Engine: unexpected error ({e})")
            return self._fallback_params(query)

    def _expand_compound_words(self, fts_string: str) -> str:
        """Expand compound words to include both spaced and non-spaced versions."""
        terms = [t.strip() for t in fts_string.split('|')]
        expanded = set(terms)

        for term in terms:
            if ' ' in term:
                expanded.add(term.replace(' ', ''))

        return ' | '.join(sorted(expanded))

    def _fallback_params(self, raw_query: str) -> SearchParams:
        """Generate fallback parameters when LLM fails."""
        normalized = raw_query.strip().lower()
        fts_terms = [normalized]

        if raw_query != normalized:
            fts_terms.append(raw_query)

        return SearchParams(
            corrected_natural_query=raw_query,
            fts_search_string=" | ".join(fts_terms)
        )


def analyze_query_sync(raw_query: str, groq_api_key: str, timeout: float = 2.0) -> SearchParams:
    """Synchronous wrapper for query analysis."""
    engine = SearchIntelligence(groq_api_key, timeout)
    return asyncio.run(engine.analyze_query(raw_query))
