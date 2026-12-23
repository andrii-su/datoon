"""Selectable token counters for datoon's token estimates.

A tokenizer is chosen with one value in one of two forms:

* a spec string ``kind[:arg]``:

  - ``auto`` (default): ``tiktoken:o200k_base`` when tiktoken is installed,
    else ``chars:3``. The only spec that falls back silently.
  - ``chars`` / ``chars:<N>``: ``ceil(len(text) / N)``, default ``N = 3``.
  - ``tiktoken`` / ``tiktoken:<encoding>``: default ``o200k_base``; needs
    ``datoon[tokens]``.
  - ``claude:<model-id>``: Anthropic token counting API; needs
    ``datoon[claude]`` and Anthropic credentials in the environment.
  - ``hf:<repo-id>``: a Hugging Face ``tokenizers`` tokenizer; needs
    ``datoon[hf]``.

* any callable ``str -> int``, reported as ``custom``.

Every count is an estimate of the payload's own tokens and is never below 1.
Optional packages are imported lazily, so datoon stays importable without them.
"""

from __future__ import annotations

import hashlib
import math
import threading
from collections import OrderedDict
from collections.abc import Callable
from functools import lru_cache
from typing import Any, NamedTuple

from datoon.errors import DatoonError

__all__ = [
    "DEFAULT_TOKENIZER",
    "TOKENIZER_ENV_VAR",
    "TokenCounter",
    "estimate_tokens",
    "is_network_tokenizer",
    "resolve_tokenizer",
]

TokenCounter = Callable[[str], int]

DEFAULT_TOKENIZER = "auto"
TOKENIZER_ENV_VAR = "DATOON_TOKENIZER"

# o200k_base matches GPT-4o and the o-series; closer to modern targets than
# the older cl100k_base.
DEFAULT_TIKTOKEN_ENCODING = "o200k_base"
DEFAULT_CHARS_PER_TOKEN = 3.0
CUSTOM_TOKENIZER_NAME = "custom"

# A single ASCII character the Claude counter sends once per model to measure
# the message framing that count_tokens adds around the payload.
_CLAUDE_OVERHEAD_MARKER = "x"
_CLAUDE_COUNT_CACHE_SIZE = 4096
_SPEC_CACHE_SIZE = 32

# Spec kinds that send the counted text to, or download files from, a remote
# service chosen by the spec. Callers that take specs from untrusted input
# must not accept these.
_NETWORK_KINDS = frozenset({"claude", "hf"})

_SPEC_HELP = (
    "Expected one of: auto, chars[:N], tiktoken[:ENCODING], claude:MODEL_ID, "
    "hf:REPO_ID, or a callable str -> int."
)


def is_network_tokenizer(spec: str) -> bool:
    """Tell whether a spec string names a counter that talks to a remote service."""
    return spec.strip().partition(":")[0].strip().lower() in _NETWORK_KINDS


def _missing_package(kind: str, package: str, extra: str) -> DatoonError:
    """Build the error raised when an explicit spec needs an absent package."""
    return DatoonError(
        f"The '{kind}' tokenizer needs the '{package}' package: "
        f'pip install "datoon[{extra}]"'
    )


def _chars_counter(arg: str) -> tuple[TokenCounter, str]:
    """Build the character-heuristic counter, ``ceil(len / N)``."""
    if not arg:
        chars_per_token = DEFAULT_CHARS_PER_TOKEN
    else:
        try:
            chars_per_token = float(arg)
        except ValueError:
            chars_per_token = math.nan
        if not math.isfinite(chars_per_token) or chars_per_token <= 0:
            raise DatoonError(
                f"Invalid tokenizer 'chars:{arg}': N must be a number greater than 0."
            )

    def count(text: str) -> int:
        return max(1, math.ceil(len(text) / chars_per_token))

    return count, f"chars:{chars_per_token:g}"


def _tiktoken_counter(encoding_name: str) -> tuple[TokenCounter, str]:
    """Build a tiktoken counter; raises when tiktoken or the encoding is absent."""
    try:
        import tiktoken  # type: ignore
    except ImportError as exc:
        raise _missing_package("tiktoken", "tiktoken", "tokens") from exc

    try:
        encoder = tiktoken.get_encoding(encoding_name)
    except ValueError as exc:
        raise DatoonError(
            f"Unknown tiktoken encoding '{encoding_name}': {exc}"
        ) from exc
    except Exception as exc:  # first use downloads the encoding file
        raise DatoonError(
            f"Could not load tiktoken encoding '{encoding_name}': "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    def count(text: str) -> int:
        return max(1, len(encoder.encode(text)))

    return count, f"tiktoken:{encoding_name}"


def _auto_counter() -> tuple[TokenCounter, str]:
    """Pick tiktoken o200k_base when installed, else the char heuristic."""
    try:
        import tiktoken  # type: ignore  # noqa: F401
    except ImportError:
        return _chars_counter("")
    return _tiktoken_counter(DEFAULT_TIKTOKEN_ENCODING)


def _anthropic_client() -> Any:
    """Create an Anthropic client that resolves credentials the SDK's own way.

    Kept as a module-level builder so tests can replace it with a fake client.
    """
    try:
        import anthropic
    except ImportError as exc:
        raise _missing_package("claude", "anthropic", "claude") from exc

    try:
        return anthropic.Anthropic()
    except anthropic.AnthropicError as exc:
        raise DatoonError(
            f"Could not create an Anthropic client: {type(exc).__name__}: {exc}"
        ) from exc


def _claude_counter(model: str, client: Any) -> TokenCounter:
    """Build a counter backed by the Anthropic token counting API.

    ``count_tokens`` counts a whole user message, not a bare string, so the
    counter subtracts a per-model framing overhead measured once: it counts a
    one-character message and takes ``overhead = count(marker) - 1``. This is
    an approximation; Anthropic documents the count as an estimate and does not
    state that the overhead is constant. Counts are cached per text, keyed by
    the text's SHA-256 digest so the cache holds no copy of any payload, and
    the result is never below 1. Empty text returns 1 without an API call.
    """

    def count_message(text: str) -> int:
        try:
            response = client.messages.count_tokens(
                model=model, messages=[{"role": "user", "content": text}]
            )
        except Exception as exc:  # SDK/network errors vary; surface as DatoonError
            # The SDK raises TypeError when no credentials resolve.
            if isinstance(exc, TypeError) and "authentication" in str(exc).lower():
                raise DatoonError(
                    "The 'claude' tokenizer needs Anthropic credentials: set "
                    "ANTHROPIC_API_KEY in the environment."
                ) from exc
            raise DatoonError(
                f"Anthropic token counting failed for model '{model}': "
                f"{type(exc).__name__}: {exc}"
            ) from exc
        return int(response.input_tokens)

    overhead = count_message(_CLAUDE_OVERHEAD_MARKER) - 1

    def count(text: str) -> int:
        if not text:
            return 1
        return max(1, count_message(text) - overhead)

    return _digest_lru_cache(count, _CLAUDE_COUNT_CACHE_SIZE)


class _CacheInfo(NamedTuple):
    """Cache statistics, with the fields of ``functools.lru_cache``'s."""

    hits: int
    misses: int
    maxsize: int
    currsize: int


def _digest_lru_cache(count: TokenCounter, maxsize: int) -> TokenCounter:
    """Wrap ``count`` in an LRU cache keyed by the SHA-256 digest of the text.

    ``functools.lru_cache`` would keep every cached text alive, so a
    long-running service would hold up to ``maxsize`` full payloads per model.
    A 32-byte digest per entry gives the same hits without keeping user data.
    Thread-safe; two threads that miss on the same text may both call
    ``count``, which only costs a duplicate API call. Failed counts are not
    cached. Like an ``lru_cache`` function, the result has ``cache_info()`` and
    ``cache_clear()``, which the counter offered before.
    """
    cache: OrderedDict[bytes, int] = OrderedDict()
    lock = threading.Lock()
    stats = {"hits": 0, "misses": 0}

    def cached(text: str) -> int:
        key = hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest()
        with lock:
            if key in cache:
                stats["hits"] += 1
                cache.move_to_end(key)
                return cache[key]
            stats["misses"] += 1
        value = count(text)
        with lock:
            cache[key] = value
            cache.move_to_end(key)
            while len(cache) > maxsize:
                cache.popitem(last=False)
        return value

    def cache_info() -> _CacheInfo:
        with lock:
            return _CacheInfo(stats["hits"], stats["misses"], maxsize, len(cache))

    def cache_clear() -> None:
        with lock:
            cache.clear()
            stats["hits"] = stats["misses"] = 0

    cached.cache_info = cache_info  # type: ignore[attr-defined]
    cached.cache_clear = cache_clear  # type: ignore[attr-defined]
    return cached


def _hf_tokenizer(repo_id: str) -> Any:
    """Load a Hugging Face tokenizer by repo id.

    Kept as a module-level builder so tests can replace it with a fake.
    """
    try:
        from tokenizers import Tokenizer  # type: ignore
    except ImportError as exc:
        raise _missing_package("hf", "tokenizers", "hf") from exc

    try:
        return Tokenizer.from_pretrained(repo_id)
    except Exception as exc:  # hub/network errors vary; surface as DatoonError
        raise DatoonError(
            f"Could not load Hugging Face tokenizer '{repo_id}': "
            f"{type(exc).__name__}: {exc}"
        ) from exc


def _hf_counter(tokenizer: Any) -> TokenCounter:
    """Build a counter over a loaded ``tokenizers.Tokenizer``.

    Works with tokenizers 0.x, where ``Tokenizer.encode`` exists, and 1.x,
    where encoding goes through ``Tokenizer.compile()``.

    The count covers the payload text only, as it would appear inside a larger
    prompt: special tokens (BOS/EOS) are not added, and any truncation or
    padding stored in the repo's ``tokenizer.json`` is switched off, so a
    payload is neither cut at ``max_length`` nor padded up to a fixed length.
    """
    if hasattr(tokenizer, "compile"):  # tokenizers >= 1.0
        try:
            compiled = tokenizer.compile()
        except Exception as exc:  # unknown component or setting in tokenizer.json
            raise DatoonError(
                f"Could not prepare Hugging Face tokenizer: {type(exc).__name__}: {exc}"
            ) from exc

        def count_compiled(text: str) -> int:
            encoding = compiled.encode(
                text, add_special_tokens=False, padding=None, truncation=None
            )
            return max(1, len(encoding.ids))

        return count_compiled

    # tokenizers 0.x: the tokenizer is datoon's own copy, so switch it off here.
    tokenizer.no_truncation()
    tokenizer.no_padding()

    def count(text: str) -> int:
        return max(1, len(tokenizer.encode(text, add_special_tokens=False).ids))

    return count


@lru_cache(maxsize=_SPEC_CACHE_SIZE)
def _resolve_spec(spec: str) -> tuple[TokenCounter, str]:
    """Resolve one spec string to a counter; cached so clients load once."""
    kind, separator, arg = spec.strip().partition(":")
    kind = kind.strip().lower()
    arg = arg.strip()

    if kind == "auto":
        if separator:
            raise DatoonError(f"Invalid tokenizer '{spec}': 'auto' takes no argument.")
        return _auto_counter()
    if kind == "chars":
        if separator and not arg:
            raise DatoonError(f"Invalid tokenizer '{spec}': missing N after 'chars:'.")
        return _chars_counter(arg)
    if kind == "tiktoken":
        if separator and not arg:
            raise DatoonError(
                f"Invalid tokenizer '{spec}': missing encoding after 'tiktoken:'."
            )
        return _tiktoken_counter(arg or DEFAULT_TIKTOKEN_ENCODING)
    if kind == "claude":
        if not arg:
            raise DatoonError(
                "The 'claude' tokenizer needs a model id, "
                "e.g. 'claude:claude-opus-5-5'."
            )
        return _claude_counter(arg, _anthropic_client()), f"claude:{arg}"
    if kind == "hf":
        if not arg:
            raise DatoonError(
                "The 'hf' tokenizer needs a Hugging Face repo id, "
                "e.g. 'hf:Qwen/Qwen2.5-7B-Instruct'."
            )
        return _hf_counter(_hf_tokenizer(arg)), f"hf:{arg}"

    raise DatoonError(f"Unknown tokenizer '{spec}'. {_SPEC_HELP}")


def resolve_tokenizer(spec: str | TokenCounter) -> tuple[TokenCounter, str]:
    """Resolve a tokenizer spec or callable to ``(counter, name)``.

    The name is what reports show: ``custom`` for a callable, and the resolved
    form for a spec string (``auto`` becomes ``tiktoken:o200k_base`` or
    ``chars:3``). Raises ``DatoonError`` for an unknown kind, a malformed
    argument, a missing optional package or missing credentials.
    """
    if isinstance(spec, str):
        if not spec.strip():
            raise DatoonError(f"Tokenizer spec must not be empty. {_SPEC_HELP}")
        return _resolve_spec(spec)
    if callable(spec):
        return spec, CUSTOM_TOKENIZER_NAME
    raise DatoonError(
        f"Tokenizer must be a spec string or a callable, got {type(spec).__name__}. "
        f"{_SPEC_HELP}"
    )


def estimate_tokens(
    text: str, tokenizer: str | TokenCounter = DEFAULT_TOKENIZER
) -> int:
    """Estimate the token count of ``text`` with the selected tokenizer.

    The result is never below 1. A custom counter must return an ``int``.
    """
    counter, name = resolve_tokenizer(tokenizer)
    count = counter(text)
    if isinstance(count, bool) or not isinstance(count, int):
        raise DatoonError(
            f"Tokenizer '{name}' returned {type(count).__name__}, expected int."
        )
    return max(1, count)
