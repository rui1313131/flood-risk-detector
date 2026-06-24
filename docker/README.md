# Local VLM (Gemma 3) via Ollama — Docker

Pipelines 2 and 3 send DEM patches to a locally hosted VLM. We use **Ollama**
(MIT) as the server and **Gemma 3 4B** as the default model. Image and model
tags are pinned for reproducibility.

## Quick start

```bash
cd docker/
docker compose up -d
docker compose exec ollama ollama pull gemma3:4b
# verify
curl -s http://localhost:11434/api/tags | jq .
```

## Notes on the model name

`Gemma4` in the spec is interpreted as **Gemma 3, 4 B variant** (`gemma3:4b`),
the smallest currently shipping vision-capable Gemma. Other tags work and can
be passed to the pipeline via `--model`:

| Tag             | Size  | Notes                          |
|-----------------|-------|--------------------------------|
| `gemma3:1b`     | ~1 GB | text-only, fastest             |
| `gemma3:4b`     | ~3 GB | **default**, vision-capable    |
| `gemma3:12b`    | ~8 GB | better quality, needs GPU      |
| `gemma3:27b`    | ~17GB | top quality, GPU only          |

Pull whichever you intend to use:

```bash
docker compose exec ollama ollama pull gemma3:12b
```

## GPU

CPU-only is fine for `gemma3:1b` and slow but workable for `gemma3:4b`.
For larger variants uncomment the `deploy.resources` block in
`docker-compose.yml` and install `nvidia-container-toolkit`.

## Tear down

```bash
docker compose down            # stop, keep models
docker compose down -v         # also delete the model volume
```
