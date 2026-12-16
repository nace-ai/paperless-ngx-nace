<a href="https://nace.ai"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/nace-ai/paperless-ngx-nace/main/docs/assets/paperless-ngx-nace-hero-dark.gif">
  <img src="https://raw.githubusercontent.com/nace-ai/paperless-ngx-nace/main/docs/assets/paperless-ngx-nace-hero-light.gif" alt="paperless-ngx-nace, by Nace.AI: Paperless-ngx reads your scans and Office files with NDI. Seven files arrive in Paperless one by one: scanned.pdf, simple-digital.pdf, invoice.docx, invoice.pptx, invoice.xlsx, invoice.html and invoice.eml. For each, Paperless asks its parsers for a score and the highest wins: Nace NDI scores 20 against Tesseract's 10 for the PDFs, Nace NDI Office scores 20 for the Office files, and Tika is off. The file goes to Nace NDI, which reads it and returns its text and a preview PDF, and then the job and the file are deleted from Nace. simple-digital.pdf already has its own text, so it is not sent. Each file lands in Paperless, and a search for the invoice number 2026-1187 finds 6 documents. The texts shown are from a real run on Paperless-ngx 3.6.1.">
</picture></a>

[![Discord: nace-ai](https://img.shields.io/badge/-nace--ai-0c9c78?labelColor=12120f&style=flat-square&logo=discord&logoColor=white)](https://discord.com/invite/nace-ai)
[![X: @NaceAI](https://img.shields.io/badge/-%40NaceAI-0c9c78?labelColor=12120f&style=flat-square&logo=x&logoColor=white)](https://x.com/NaceAI)
[![LinkedIn: Nace AI](https://img.shields.io/badge/-Nace_AI-0c9c78?labelColor=12120f&style=flat-square&logo=data:image/svg%2Bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48dGl0bGU%2BTGlua2VkSW48L3RpdGxlPjxwYXRoIGZpbGw9IndoaXRlIiBkPSJNMjAuNDQ3IDIwLjQ1MmgtMy41NTR2LTUuNTY5YzAtMS4zMjgtLjAyNy0zLjAzNy0xLjg1Mi0zLjAzNy0xLjg1MyAwLTIuMTM2IDEuNDQ1LTIuMTM2IDIuOTM5djUuNjY3SDkuMzUxVjloMy40MTR2MS41NjFoLjA0NmMuNDc3LS45IDEuNjM3LTEuODUgMy4zNy0xLjg1IDMuNjAxIDAgNC4yNjcgMi4zNyA0LjI2NyA1LjQ1NXY2LjI4NnpNNS4zMzcgNy40MzNjLTEuMTQ0IDAtMi4wNjMtLjkyNi0yLjA2My0yLjA2NSAwLTEuMTM4LjkyLTIuMDYzIDIuMDYzLTIuMDYzIDEuMTQgMCAyLjA2NC45MjUgMi4wNjQgMi4wNjMgMCAxLjEzOS0uOTI1IDIuMDY1LTIuMDY0IDIuMDY1em0xLjc4MiAxMy4wMTlIMy41NTVWOWgzLjU2NHYxMS40NTJ6TTIyLjIyNSAwSDEuNzcxQy43OTIgMCAwIC43NzQgMCAxLjcyOXYyMC41NDJDMCAyMy4yMjcuNzkyIDI0IDEuNzcxIDI0aDIwLjQ1MUMyMy4yIDI0IDI0IDIzLjIyNyAyNCAyMi4yNzFWMS43MjlDMjQgLjc3NCAyMy4yIDAgMjIuMjIyIDBoLjAwM3oiLz48L3N2Zz4%3D)](https://www.linkedin.com/company/nace-ai/)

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

Parsing is billed per page. A spreadsheet counts each 500 non-empty cells of a sheet as a
page. Prices are on https://console.nace.ai.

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

[![Discord: join the chat](https://img.shields.io/badge/Discord-join_the_chat-0c9c78?labelColor=12120f&style=for-the-badge&logo=discord&logoColor=white)](https://discord.com/invite/nace-ai)
[![Follow @NaceAI on X](https://img.shields.io/badge/Follow-%40NaceAI-0c9c78?labelColor=12120f&style=for-the-badge&logo=x&logoColor=white)](https://x.com/NaceAI)
[![Follow Nace AI on LinkedIn](https://img.shields.io/badge/Follow-Nace_AI-0c9c78?labelColor=12120f&style=for-the-badge&logo=data:image/svg%2Bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48dGl0bGU%2BTGlua2VkSW48L3RpdGxlPjxwYXRoIGZpbGw9IndoaXRlIiBkPSJNMjAuNDQ3IDIwLjQ1MmgtMy41NTR2LTUuNTY5YzAtMS4zMjgtLjAyNy0zLjAzNy0xLjg1Mi0zLjAzNy0xLjg1MyAwLTIuMTM2IDEuNDQ1LTIuMTM2IDIuOTM5djUuNjY3SDkuMzUxVjloMy40MTR2MS41NjFoLjA0NmMuNDc3LS45IDEuNjM3LTEuODUgMy4zNy0xLjg1IDMuNjAxIDAgNC4yNjcgMi4zNyA0LjI2NyA1LjQ1NXY2LjI4NnpNNS4zMzcgNy40MzNjLTEuMTQ0IDAtMi4wNjMtLjkyNi0yLjA2My0yLjA2NSAwLTEuMTM4LjkyLTIuMDYzIDIuMDYzLTIuMDYzIDEuMTQgMCAyLjA2NC45MjUgMi4wNjQgMi4wNjMgMCAxLjEzOS0uOTI1IDIuMDY1LTIuMDY0IDIuMDY1em0xLjc4MiAxMy4wMTlIMy41NTVWOWgzLjU2NHYxMS40NTJ6TTIyLjIyNSAwSDEuNzcxQy43OTIgMCAwIC43NzQgMCAxLjcyOXYyMC41NDJDMCAyMy4yMjcuNzkyIDI0IDEuNzcxIDI0aDIwLjQ1MUMyMy4yIDI0IDI0IDIzLjIyNyAyNCAyMi4yNzFWMS43MjlDMjQgLjc3NCAyMy4yIDAgMjIuMjIyIDBoLjAwM3oiLz48L3N2Zz4%3D)](https://www.linkedin.com/company/nace-ai/)
