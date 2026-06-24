"""
Ollama HTTP client — sends terrain patches to a Dockerized local VLM.

Endpoint: http://<host>:11434 (default). The Docker setup is in ``docker/``.

The pipeline-2/3 contract:
    * One request per sink patch.
    * Prompt is the human-readable text block from
      ``terrain_vectorizer.build_prompt_block`` (CSV grid + stats).
    * Returns the model's free-form analysis as a string.
    * A run-level manifest captures: model name, model digest, prompt template
      hash, options (temperature, seed), Ollama version. This is what makes
      the run reproducible, not bit-exact output.

Determinism caveat
------------------
LLM sampling is not bit-exact across hardware even with seed and temp=0.
The manifest pins the *inputs*; the pipeline persists the *outputs* alongside
those inputs so a re-run can be diffed.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Iterable, Optional


DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "gemma3:4b"

# Versioned prompt template — bump when the analysis instructions change.
PROMPT_TEMPLATE_VERSION = "1"
ANALYSIS_INSTRUCTIONS = """\
You are a terrain analyst. Below is one candidate "depression" detected by a
FillSink (Wang & Liu) algorithm on a real DEM. The 32×32 (or 64×64) grid
contains elevation values relative to the patch centre, in metres.

Decide:
  1. Is this likely a real, hydrologically meaningful depression (not a
     scanning artefact, not a single-pixel pit)?
  2. Plausible cause: natural basin, sediment-dammed valley, sinkhole, or
     human-made (pond, mine pit, etc.)?
  3. Practical flood-risk concern: low / medium / high, with one-sentence reason.

Reply as JSON: {"real": true|false, "cause": "...", "risk": "low|medium|high",
"reason": "..."}

Patch:
"""


# --------------------------------------------------------------------------- #
# Data classes
# --------------------------------------------------------------------------- #

@dataclass
class VLMResponse:
    sink_id: int
    prompt: str
    response: str
    model: str
    elapsed_s: float


# --------------------------------------------------------------------------- #
# HTTP helpers
# --------------------------------------------------------------------------- #

def _post_json(url: str, body: dict, *, timeout: float = 600.0) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "flood-risk-detector/0.1"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


# --------------------------------------------------------------------------- #
# Server inspection (for the manifest)
# --------------------------------------------------------------------------- #

def server_version(host: str = DEFAULT_HOST) -> Optional[str]:
    try:
        with urllib.request.urlopen(f"{host}/api/version", timeout=3) as r:
            return json.loads(r.read().decode("utf-8")).get("version")
    except Exception:
        return None


def model_info(model: str, host: str = DEFAULT_HOST) -> dict:
    """
    Calls ``POST /api/show`` to retrieve model digest, parameters, etc.

    The digest pins the actual weights — same model-name with a re-pulled
    image can have a different digest. This is what makes "I ran model X"
    actually reproducible.
    """
    try:
        return _post_json(f"{host}/api/show", {"name": model}, timeout=10)
    except Exception as e:
        return {"error": str(e)}


def server_available(host: str = DEFAULT_HOST) -> bool:
    return server_version(host) is not None


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #

def generate(
    prompt: str,
    *,
    images: list[str] | None = None,
    model: str = DEFAULT_MODEL,
    host: str = DEFAULT_HOST,
    temperature: float = 0.0,
    seed: int = 42,
    num_predict: int = 512,
    timeout: float = 600.0,
) -> tuple[str, float]:
    """
    Send one prompt to Ollama, return ``(response_text, elapsed_seconds)``.

    Defaults aim for low-variance output: temperature=0, fixed seed.

    Parameters
    ----------
    images : list[str] | None
        Optional list of base64-encoded image strings for vision models
        (e.g. Gemma 3 multimodal). Each string is the raw base64 content
        (no ``data:`` URI prefix). Ollama passes these to the model's
        vision encoder alongside the text prompt.
    """
    body = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "seed": seed,
            "num_predict": num_predict,
        },
    }
    if images:
        body["images"] = images
    t0 = time.time()
    out = _post_json(f"{host}/api/generate", body, timeout=timeout)
    return out.get("response", ""), time.time() - t0


def analyze_patches(
    prompt_blocks: Iterable[tuple[int, str]],
    *,
    model: str = DEFAULT_MODEL,
    host: str = DEFAULT_HOST,
    temperature: float = 0.0,
    seed: int = 42,
    mock: bool = False,
    progress: bool = True,
) -> list[VLMResponse]:
    """
    Run the analysis instructions against each ``(sink_id, prompt_block)``
    pair. With ``mock=True`` no HTTP call is made — useful for CI / offline
    smoke-testing the pipeline shape.
    """
    out: list[VLMResponse] = []
    for i, (sink_id, block) in enumerate(prompt_blocks, 1):
        full_prompt = ANALYSIS_INSTRUCTIONS + block

        if mock:
            response = json.dumps({
                "real": True,
                "cause": "(mock) sediment-dammed basin",
                "risk": "medium",
                "reason": "(mock) no model contacted; this is placeholder output.",
            }, ensure_ascii=False)
            elapsed = 0.0
        else:
            response, elapsed = generate(
                full_prompt, model=model, host=host,
                temperature=temperature, seed=seed,
            )

        out.append(VLMResponse(
            sink_id=sink_id, prompt=full_prompt,
            response=response, model=model, elapsed_s=elapsed,
        ))
        if progress:
            print(f"      VLM {i}/{len(list(prompt_blocks)) if not isinstance(prompt_blocks, list) else len(prompt_blocks)}: "
                  f"sink={sink_id}  {elapsed:.2f}s")
    return out


# --------------------------------------------------------------------------- #
# Manifest helpers
# --------------------------------------------------------------------------- #

def prompt_template_hash() -> str:
    """sha256 of the analysis instructions — pinned in the run manifest."""
    return hashlib.sha256(ANALYSIS_INSTRUCTIONS.encode("utf-8")).hexdigest()


def vlm_run_meta(
    *,
    model: str,
    host: str,
    mock: bool,
) -> dict:
    """Manifest-shaped dict describing the VLM side of a run."""
    if mock:
        return {
            "mock": True,
            "model_requested": model,
            "prompt_template_version": PROMPT_TEMPLATE_VERSION,
            "prompt_template_sha256": prompt_template_hash(),
        }
    info = model_info(model, host=host)
    return {
        "mock": False,
        "host": host,
        "ollama_version": server_version(host),
        "model_requested": model,
        "model_digest": (info.get("modelfile") or {}) and info.get("digest")
                        or info.get("details", {}).get("digest"),
        "model_details": info.get("details"),
        "prompt_template_version": PROMPT_TEMPLATE_VERSION,
        "prompt_template_sha256": prompt_template_hash(),
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description="Ollama smoke-test client.")
    p.add_argument("--host", default=DEFAULT_HOST)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--prompt", default="Reply with the single word OK.")
    args = p.parse_args()

    print(f"server: {server_version(args.host)}")
    print(f"model_info: {json.dumps(model_info(args.model, args.host), indent=2)[:500]}")
    if server_available(args.host):
        text, dt = generate(args.prompt, model=args.model, host=args.host)
        print(f"\n[reply in {dt:.2f}s]\n{text}")
    else:
        print("Ollama unreachable — start it via `cd docker && docker compose up -d`")
