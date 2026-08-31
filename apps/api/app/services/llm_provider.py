from typing import Protocol, List, Dict, Any, Optional
import httpx, json, os, re

class LLMProvider(Protocol):
    async def generate(self, messages: List[Dict[str,str]], **kwargs) -> str: ...
    async def structured_output(self, messages: List[Dict[str,str]], schema: Dict[str,Any], **kwargs) -> Dict[str,Any]: ...

class MockProvider:
    """Fallback deterministic provider - no external API needed. Generates rule-based SQL from patterns."""
    async def generate(self, messages: List[Dict[str,str]], **kwargs) -> str:
        prompt = messages[-1]["content"] if messages else ""
        # Very simplified mock - will be replaced by real provider if key present
        return json.dumps({"sql": "SELECT 1", "explanation": "Mock provider used - configure LLM API key for full AI"})

    async def structured_output(self, messages: List[Dict[str,str]], schema: Dict[str,Any], **kwargs) -> Dict[str,Any]:
        # Combine all messages to extract table and intent
        full_text = " ".join([m.get("content","") for m in messages])
        prompt = messages[-1]["content"] if messages else ""
        # Try to extract table name from system prompt (look for Use table "xxx")
        table_match = re.search(r'Use table\s+"([^"]+)"', full_text) or re.search(r'table\s+"([^"]+)"', full_text)
        explicit_table = table_match.group(1) if table_match else None
        return await self._rule_based_sql(prompt, schema, explicit_table=explicit_table, full_context=full_text)

    async def _rule_based_sql(self, prompt: str, schema: Dict, explicit_table: str = None, full_context: str = "") -> Dict[str, Any]:
        lower = prompt.lower()
        ctx_lower = (full_context or "").lower()
        # Determine table - prefer explicit from schema (authoritative)
        table = explicit_table or "orders"
        # Only infer table from prompt if not explicitly provided (explicit is from agent's chosen dataset)
        if not explicit_table:
            if "customers" in lower:
                table = "customers"
            elif "product" in lower:
                table = "products"
            elif "revenue" in lower or "order" in lower:
                table = "orders"
        # Schema-aware guard: if explicit table's columns don't contain order_date/amount but prompt needs them,
        # fall back to generic SELECT * to avoid "column does not exist" errors
        # Schema-aware: check for column definitions in the prompt (format "- colname (type):")
        # Avoid false positives from metric definitions like "SUM(orders.amount)"
        has_order_date = "- order_date" in ctx_lower
        has_amount = "- amount" in ctx_lower
        has_customer_id = "- customer_id" in ctx_lower
        has_employees = "- employees" in ctx_lower
        has_product = "- product" in ctx_lower
        needs_date = any(k in lower for k in ["month","july","date","time","trend","forecast","declin","drop"])
        needs_amount = any(k in lower for k in ["revenue","amount","sales"])
        # DB-aware date handling (SQLite strftime vs Postgres SUBSTRING)
        # Note: demo orders table stores order_date as TEXT 'YYYY-MM-DD', so use text-safe extraction
        try:
            from app.core.config import settings
            is_postgres = "postgres" in settings.database_url
        except:
            is_postgres = False
        # Postgres TO_CHAR requires date type, but seed stores TEXT; use SUBSTRING which works for both TEXT and DATE
        month_expr = "SUBSTRING(order_date::text, 1, 7)" if is_postgres else "strftime('%Y-%m', order_date)"
        # Determine query pattern - expanded heuristics (schema-aware: skip patterns requiring missing columns)
        # Customers-specific: employees / lifetime_value queries
        if "employees" in lower and has_employees:
            if "most" in lower or "top" in lower or "customer" in lower:
                return {"sql": f"SELECT customer_id, name, employees FROM {table} ORDER BY employees DESC LIMIT 10", "explanation": "Top customers by employees"}
            return {"sql": f"SELECT customer_id, name, employees FROM {table} ORDER BY employees DESC LIMIT 20", "explanation": "Customers by employees"}
        if "lifetime" in lower and "- lifetime_value" in ctx_lower:
            return {"sql": f"SELECT customer_id, name, lifetime_value FROM {table} ORDER BY lifetime_value DESC LIMIT 10", "explanation": "Top customers by lifetime value"}
        if "customer" in lower and ("most" in lower or "top" in lower or "revenue" in lower or "valuable" in lower):
            if has_amount and has_customer_id:  # requires amount
                return {"sql": f"SELECT customer_id, SUM(amount) as revenue FROM {table} GROUP BY customer_id ORDER BY revenue DESC LIMIT 10", "explanation": "Top customers by revenue"}
        if "region" in lower and ("growth" in lower or "strongest" in lower):
            if has_amount:
                return {"sql": f"SELECT region, SUM(amount) as revenue FROM {table} GROUP BY region ORDER BY revenue DESC", "explanation": "Revenue by region"}
        if "product" in lower and ("declin" in lower or "growth" in lower or "investigat" in lower or "fastest" in lower):
            if has_amount:
                return {"sql": f"SELECT product, SUM(amount) as revenue FROM {table} GROUP BY product ORDER BY revenue DESC", "explanation": "Product performance analysis"}
        if "revenue" in lower and "month" in lower:
            if has_order_date and has_amount:
                return {"sql": f"SELECT {month_expr} as month, SUM(amount) as revenue FROM {table} GROUP BY month ORDER BY month", "explanation": "Monthly revenue"}
        if "compare" in lower or "between" in lower:
            if has_amount:
                return {"sql": f"SELECT region, SUM(amount) as revenue FROM {table} GROUP BY region", "explanation": "Regional comparison"}
        if "declin" in lower or "drop" in lower or "why" in lower:
            if has_order_date and has_amount:
                return {"sql": f"SELECT {month_expr} as month, SUM(amount) as revenue FROM {table} GROUP BY month ORDER BY month", "explanation": "Investigate decline over time"}
            # Fallback if missing date/amount: use generic revenue by product/region if possible
            if has_amount and "product" in ctx_lower:
                return {"sql": f"SELECT product, SUM(amount) as revenue FROM {table} GROUP BY product ORDER BY revenue DESC", "explanation": "Investigate by product (fallback - no date column)"}
        if "anomal" in lower or "unusual" in lower:
            if has_amount:
                return {"sql": f"SELECT * FROM {table} ORDER BY amount DESC LIMIT 20", "explanation": "Top transactions by amount (anomaly proxy) - deterministic ranking"}
        if "forecast" in lower:
            if has_order_date and has_amount:
                return {"sql": f"SELECT {month_expr} as month, SUM(amount) as revenue FROM {table} GROUP BY month ORDER BY month", "explanation": "Historical data for forecasting"}
        if "month" in lower and "over" in lower:
            if has_order_date and has_amount:
                return {"sql": f"SELECT {month_expr} as month, SUM(amount) as revenue FROM {table} GROUP BY month ORDER BY month", "explanation": "Month-over-month revenue"}
        # default
        return {"sql": f"SELECT * FROM {table} LIMIT 100", "explanation": "General query"}

class OpenAICompatibleProvider:
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1", model: str = "gpt-4o-mini", timeout: int = 30, max_retries: int = 3):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries

    async def generate(self, messages: List[Dict[str,str]], **kwargs) -> str:
        import asyncio, logging
        logger = logging.getLogger(__name__)
        last_error = None
        base = self.base_url.rstrip("/")
        candidates = [f"{base}/chat/completions"]
        if not base.endswith("/v1"):
            candidates.append(f"{base}/v1/chat/completions")
        for attempt in range(self.max_retries):
            # Try each candidate URL within this attempt
            for url_idx, url in enumerate(candidates):
                try:
                    timeout = kwargs.get("timeout", self.timeout)
                    async with httpx.AsyncClient(timeout=timeout) as client:
                        logger.debug(f"LLM generate attempt {attempt+1} url={url} model={self.model}")
                        r = await client.post(
                            url,
                            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                            json={"model": self.model, "messages": messages, "temperature": kwargs.get("temperature", 0.1)}
                        )
                        if r.status_code == 404 and url_idx < len(candidates) - 1:
                            logger.warning(f"LLM endpoint 404 at {url}, trying fallback {candidates[url_idx+1]}")
                            last_error = httpx.HTTPStatusError("404", request=r.request, response=r)
                            continue
                        r.raise_for_status()
                        data = r.json()
                        usage = data.get("usage")
                        if usage:
                            logger.info(f"LLM usage model={self.model} prompt_tokens={usage.get('prompt_tokens')} completion_tokens={usage.get('completion_tokens')}")
                        return data["choices"][0]["message"]["content"]
                except httpx.HTTPStatusError as e:
                    last_error = e
                    # If 404 and we have more candidates, try next URL without counting as retry
                    if e.response.status_code == 404 and url_idx < len(candidates) - 1:
                        logger.warning(f"LLM 404 at {url}, trying next candidate")
                        continue
                    if e.response.status_code in (400,401,403,422):
                        logger.warning(f"LLM non-retryable error {e.response.status_code}")
                        raise
                    if e.response.status_code in (429,500,502,503,504) and attempt < self.max_retries - 1:
                        wait = (2 ** attempt) + (attempt * 0.1)
                        logger.warning(f"LLM retry {attempt+1}/{self.max_retries} after {wait:.1f}s status={e.response.status_code}")
                        await asyncio.sleep(wait)
                        break  # retry outer attempt
                    raise
                except (httpx.TimeoutException, httpx.ConnectError) as e:
                    last_error = e
                    if attempt < self.max_retries - 1:
                        wait = (2 ** attempt)
                        logger.warning(f"LLM timeout/connect retry {attempt+1}/{self.max_retries} after {wait:.1f}s")
                        await asyncio.sleep(wait)
                        break
                    raise
            else:
                # All candidates exhausted without break -> go to next attempt (if any)
                continue
            # If we broke due to retry, continue outer loop
            if last_error and isinstance(last_error, httpx.HTTPStatusError) and last_error.response.status_code in (429,500,502,503,504):
                continue
            if last_error and isinstance(last_error, (httpx.TimeoutException, httpx.ConnectError)):
                continue
            break
        if last_error:
            raise last_error
        raise RuntimeError("LLM generate failed after retries")

    async def structured_output(self, messages: List[Dict[str,str]], schema: Dict[str,Any], **kwargs) -> Dict[str,Any]:
        # Use json mode with validation
        import logging
        logger = logging.getLogger(__name__)
        sys_msg = {"role":"system","content": f"You must output valid JSON matching this schema: {json.dumps(schema)}. Only output JSON."}
        msgs = [sys_msg] + messages
        text = await self.generate(msgs, **kwargs)
        # extract json
        m = re.search(r'\{.*\}', text, re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group(0))
                # Validate schema keys present
                for k in schema.keys():
                    if k not in parsed:
                        logger.warning(f"Structured output missing key {k}")
                        parsed[k] = ""
                return parsed
            except Exception as e:
                logger.warning(f"Failed to parse structured JSON: {e}")
                pass
        # Fallback: return minimal
        return {"sql": "SELECT 1", "explanation": text[:500]}

def get_provider() -> LLMProvider:
    from app.core.config import settings
    import logging
    logger = logging.getLogger(__name__)
    # priority: xKiro Anthropic proxy > OpenAI > Anthropic > Google > Mistral > DeepSeek > Qwen > Ollama > Mock
    # xKiro / custom Anthropic proxy (ANTHROPIC_BASE_URL + ANTHROPIC_AUTH_TOKEN)
    if settings.anthropic_base_url and settings.anthropic_auth_token:
        # xKiro provides OpenAI-compatible API at https://api.xkiro.com
        # Ensure base URL does not double-add /chat/completions path handling is in provider
        base = settings.anthropic_base_url.rstrip("/")
        # If base already ends with /v1, keep; otherwise provider will append /chat/completions directly
        model = settings.anthropic_default_sonnet_model or "qwen/qwen3-max:free"
        logger.info(f"Using Anthropic proxy provider at {base} model={model}")
        return OpenAICompatibleProvider(settings.anthropic_auth_token, base, model)
    if settings.openai_api_key:
        # Detect if key looks like NVIDIA nvapi (skip OpenAI provider if so, use Mock)
        if settings.openai_api_key.startswith("nvapi-"):
            logger.info("OPENAI_API_KEY looks like NVIDIA nvapi, using MockProvider fallback")
        else:
            logger.info("Using OpenAI provider")
            return OpenAICompatibleProvider(settings.openai_api_key, "https://api.openai.com/v1", "gpt-4o-mini")
    if settings.anthropic_api_key:
        logger.info("Using Anthropic provider")
        return OpenAICompatibleProvider(settings.anthropic_api_key, "https://api.anthropic.com/v1", "claude-3-5-sonnet-20240620")
    if settings.google_api_key:
        logger.info("Using Google provider (OpenAI-compatible proxy)")
        return OpenAICompatibleProvider(settings.google_api_key, "https://generativelanguage.googleapis.com/v1", "gemini-1.5-flash")
    if settings.mistral_api_key:
        logger.info("Using Mistral provider")
        return OpenAICompatibleProvider(settings.mistral_api_key, "https://api.mistral.ai/v1", "mistral-large-latest")
    if settings.deepseek_api_key:
        logger.info("Using DeepSeek provider")
        return OpenAICompatibleProvider(settings.deepseek_api_key, "https://api.deepseek.com", "deepseek-chat")
    if settings.qwen_api_key:
        logger.info("Using Qwen provider")
        return OpenAICompatibleProvider(settings.qwen_api_key, "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen-plus")
    if settings.ollama_base_url:
        logger.info(f"Using Ollama provider at {settings.ollama_base_url}")
        return OpenAICompatibleProvider("ollama", f"{settings.ollama_base_url}/v1", "llama3.1")
    logger.info("No LLM API key configured, using MockProvider (deterministic)")
    return MockProvider()
