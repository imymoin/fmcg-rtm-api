import json

from app.db import Database
from app.errors import DomainError
from app.repositories.products import ProductRepository
from app.schemas import ParsedNoteResponse
from app.services.llm_client import LLMClient

SYSTEM_PROMPT = """You extract order lines from a field sales rep's note.
Match each requested product to one SKU from the catalog. Never invent SKU codes.
Convert number words to integers. If a product is not in the catalog, or its
quantity is missing or ambiguous, put that phrase in "unmatched".
Reply with JSON only:
{"items": [{"sku_code": "...", "qty": 1}], "unmatched": ["..."]}"""


class NoteParserService:
    """Suggests order lines. It never creates an order: the rep confirms first."""

    def __init__(self, database: Database, llm: LLMClient) -> None:
        self._db = database
        self._llm = llm

    def parse(self, note: str) -> ParsedNoteResponse:
        with self._db.connection() as conn:
            catalog = ProductRepository(conn).list_catalog()

        user = json.dumps({
            "catalog": [{"sku_code": p.sku_code, "name": p.name} for p in catalog],
            "note": note,
        })
        result = self._llm.complete_json(SYSTEM_PROMPT, user)
        return self._validate(result, {p.sku_code for p in catalog})

    @staticmethod
    def _validate(result: dict, known_skus: set[str]) -> ParsedNoteResponse:
        """Model output is untrusted: keep only real SKUs with positive integers."""
        if not isinstance(result, dict) or not isinstance(result.get("items"), list):
            raise DomainError("LLM_REQUEST_FAILED",
                              "The LLM response did not match the expected shape.", status=502)
        quantities: dict[str, int] = {}
        raw_unmatched = result.get("unmatched")
        unmatched = [str(u) for u in raw_unmatched] if isinstance(raw_unmatched, list) else []
        for item in result["items"]:
            sku = item.get("sku_code") if isinstance(item, dict) else None
            qty = item.get("qty") if isinstance(item, dict) else None
            if isinstance(sku, str) and sku in known_skus and type(qty) is int and qty > 0:
                quantities[sku] = quantities.get(sku, 0) + qty
            else:
                unmatched.append(json.dumps(item))
        return ParsedNoteResponse(
            items=[{"sku_code": s, "qty": q} for s, q in quantities.items()],
            unmatched=unmatched)
