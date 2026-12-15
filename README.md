# paperless-ngx-nace

A [Paperless-ngx](https://github.com/paperless-ngx/paperless-ngx) parser plugin that reads scanned
PDFs and images with Nace Document Intelligence (NDI), in place of Tesseract.

- **Scans and photos** (PDF, PNG, JPEG, TIFF, WebP) go to NDI. The text it returns becomes the
  document's content, so search, auto-matching and the AI features in Paperless work on it.
- **PDFs that already have text** keep their own text when Paperless's OCR mode is `auto` (the
  default). They are not sent to NDI and cost nothing. With OCR mode `off`, nothing is sent.
- **BMP, GIF and HEIC** stay with Tesseract.
- Each file is deleted from Nace, together with its parse job, once it has been read.

Tested with Paperless-ngx 3.6.1.

## Quick start

1. Sign in at https://console.nace.ai/dashboard and create a key under **API Keys**.
2. Add an init script that installs the plugin when the container starts:

   ```bash
   #!/bin/bash
   # ./paperless-init/install-nace.sh  (owned by root, not writable by others)
   pip install --root-user-action=ignore paperless-ngx-nace
   ```

3. Mount the script and set the key in `docker-compose.yml`:

   ```yaml
   services:
     webserver:
       environment:
         PAPERLESS_NACE_API_KEY: nace_sk_...
       volumes:
         - ./paperless-init:/custom-cont-init.d:ro
   ```

4. Restart. The log shows:

   ```
   Loaded third-party parser 'Nace NDI' v0.1.0 by Nace AI (entrypoint: 'nace').
   ```

On bare metal, `pip install paperless-ngx-nace` into the environment that runs Paperless and
restart all its services.

## Settings

| Variable | Default | |
| --- | --- | --- |
| `PAPERLESS_NACE_API_KEY` | | Without it the plugin does nothing and Tesseract runs as before. |
| `PAPERLESS_NACE_PARSE_MODE` | `low` | `low`, `medium` or `high`. Higher modes cost more per page. |
| `PAPERLESS_REMOTE_OCR_MODE` | `always` | Paperless's own setting. `workflow_only` sends a document to NDI only when a workflow asks for remote OCR; everything else uses Tesseract. |
| `PAPERLESS_OCR_MODE` | `auto` | Paperless's own setting. `force` and `redo` send PDFs that have text to NDI too; `off` sends nothing. |

Parsing is billed per page. Prices are on https://console.nace.ai.

## Limits

- **No archive PDF.** Paperless keeps the original file and stores NDI's text as the content;
  it does not write a searchable PDF/A copy, as Tesseract does. Selecting text inside the viewer
  works only for PDFs that already had text.
- **A failed read fails the import.** If NDI cannot be reached or the key is wrong, Paperless
  reports the error on the task and the file stays out, the same as with its Azure engine.
- Documents leave your server for console.nace.ai to be read.

## Development

```bash
uv sync
uv run pytest                                     # against a fake NDI, no network
NACE_API_KEY_LIVE=nace_sk_... uv run pytest -m live   # two real parses
```

The test scans in `tests/data/` are generated images with invented text.

## Support

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai

X: https://x.com/NaceAI

LinkedIn: https://www.linkedin.com/company/nace-ai/
