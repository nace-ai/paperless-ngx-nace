# paperless-ngx-nace

A [Paperless-ngx](https://github.com/paperless-ngx/paperless-ngx) parser plugin that reads
documents with Nace Document Intelligence (NDI). The text NDI returns becomes the document's
content, so search, auto-matching and the AI features in Paperless work on it.

| Files | What the plugin does |
| --- | --- |
| Scanned PDFs and images (PNG, JPEG, TIFF, WebP) | NDI reads them, in place of Tesseract. |
| PDFs that already have text | They keep their own text when Paperless's OCR mode is `auto` (the default) and are not sent to NDI. With OCR mode `off`, nothing is sent. |
| Word (`.docx`, `.doc`) and PowerPoint (`.pptx`) | NDI reads them and returns a PDF of each, which Paperless shows in its viewer. |
| Excel (`.xlsx`) and email (`.eml`) | NDI reads them; the plugin writes their text into a plain PDF for the viewer. |
| HTML (`.html`) | Same as Excel. Paperless cannot import HTML without the plugin. |
| BMP, GIF, HEIC, OpenDocument, RTF | Not read by NDI; they stay with Paperless's own parsers. |

Word, PowerPoint, Excel and email go to NDI only when Paperless's Tika support is off
(`PAPERLESS_TIKA_ENABLED`, off by default). With Tika on, Tika keeps reading them locally.
Without Tika, Paperless cannot import these files at all.

Each file is deleted from Nace, together with its parse job, once it has been read.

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
   Loaded third-party parser 'Nace NDI Office' v0.1.0 by Nace AI (entrypoint: 'nace_office').
   ```

On bare metal, `pip install paperless-ngx-nace` into the environment that runs Paperless and
restart all its services.

## Settings

| Variable | Default | |
| --- | --- | --- |
| `PAPERLESS_NACE_API_KEY` | | Without it the plugin does nothing and Tesseract runs as before. |
| `PAPERLESS_NACE_PARSE_MODE` | `low` | `low`, `medium` or `high`. Higher modes cost more per page. PowerPoint is always read in `high`, the only mode NDI reads it in. |
| `PAPERLESS_REMOTE_OCR_MODE` | `always` | Paperless's own setting. `workflow_only` sends a document to NDI only when a workflow asks for remote OCR; everything else uses Tesseract. |
| `PAPERLESS_OCR_MODE` | `auto` | Paperless's own setting, for PDFs and images. `force` and `redo` send PDFs that have text to NDI too; `off` sends none of them. |

Parsing is billed per page. Prices are on https://console.nace.ai.

## Limits

- **No archive PDF for scans.** Paperless keeps the original scan and stores NDI's text as the
  content; it does not write a searchable PDF/A copy, as Tesseract does. Selecting text inside
  the viewer works only for PDFs that already had text.
- **Plain previews for Excel, HTML and email.** Their viewer PDF is NDI's text in one font, not
  the original layout, and it stops after the first 100,000 characters. Search covers all of it.
- **Rebuilding thumbnails reads office files again.** Paperless's `document_thumbnails` command
  sends each Word, PowerPoint, Excel, HTML and email file to NDI again, as Tika converts it again.
- **A failed read fails the import.** If NDI cannot be reached or the key is wrong, Paperless
  reports the error on the task and the file stays out, the same as with its Azure engine.
- Documents leave your server for console.nace.ai to be read.

## Development

```bash
uv sync
uv run pytest                                     # against a fake NDI, no network
NACE_API_KEY_LIVE=nace_sk_... uv run pytest -m live   # one real parse per format
```

The test files in `tests/data/` are generated, with invented text.

## Support

For questions or support, reach out in the Nace Discord: https://discord.com/invite/nace-ai

X: https://x.com/NaceAI

LinkedIn: https://www.linkedin.com/company/nace-ai/
