# Dunning Templates

Failed-payment (dunning) email templates and cancel-reason surveys by industry, generated in the browser.

A free tool from [Diamond Ray Inc](mailto:support@liteflow.app). Questions and corrections: support@liteflow.app.

## Local Rules API

The rules data behind several Diamond Ray tools comes from **[Local Rules API](https://local-rules.vercel.app/)**, a citation-backed lookup of local business rules from official government sources (read-only public endpoint: `https://local-rules.vercel.app/v1/`). This repository links back to it so you can look up the same kind of records for your own city.

## Disclaimer: accuracy and no reliance

This tool provides general information, not legal advice, and creating or using it forms no attorney-client relationship. Rules, fees and forms change and differ by place. Records can be out of date or wrong. Check the official source linked on each item and talk to a qualified professional before relying on it.

Everything here is provided "as is", without warranty of any kind (see the LICENSE). Diamond Ray Inc and the contributors are not liable for decisions made using this software or its data.

## Trademarks and affiliation

Company, product and brand names are the property of their owners and are used only to identify the things being discussed. This project is not affiliated with, endorsed by or sponsored by Stripe or any payment processor. No third-party logos or trademarked artwork are included.

## Data and sources

| File | What it is |
|---|---|
| `src/content.py` | Original failed-payment email templates and survey questions written by Diamond Ray Inc, with a few cited legal references (FTC, California Attorney General, Innovation Canada). |

Licensing of the data: Templates are original work released under the MIT license; legal references are cited by link only.

## Run it

Needs Python 3.10+ and (for the tests only) Node 18+. The build uses the Python standard library only.

```bash
cd src && python3 build.py      # writes the static site to dist/
cd .. && python3 -m http.server 8000 --directory dist   # open http://127.0.0.1:8000
```

Optional:
- `cd src && python3 pdfgen.py` renders the PDF downloads and social image (needs `pip install playwright` and a Chrome/Chromium install).

## Tests

- browser checks such as `python3 tests/calc_check.py http://127.0.0.1:8000` or `tests/e2e_check.py` (need `pip install playwright`, a running local server, and the build above; each file's header shows its default port)
- `python3 tests/check.py http://127.0.0.1:PORT` crawls the built site (headers, SEO, links, banned-string scan). It expects Cloudflare Pages-style `_headers`, so run it against `npx wrangler pages dev dist --port PORT`; some checks also request third-party sites.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Diamond Ray Inc.
