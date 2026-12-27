# Nyshporka (Нишпорка) and Supriaha

[Nyshporka](https://nyshporka.online/pro) reads handwritten Cyrillic and Latin registers, mainly from Ukrainian, Moldovan and Polish archives. Supriaha (Супряга) is its shared pool of machine-read text. On 27 December 2026 the [catalogue](https://nyshporka.online/supriaha) showed 76,211 books and about 19 million pages. For Ukraine-linked families check it before reading a scan by hand and before starting a new recognition run.

Everything here is machine text: useful for finding a page, never evidence by itself.

## 1. Choose a route

| Route | Good for | Needs |
| --- | --- | --- |
| Public catalogue in a browser | Whether a book is already read, by reference, village or title | Nothing |
| [Connector](https://nyshporka.online/connector) (MCP), `https://nyshporka.online/connector/mcp` | Searching names in the text of pooled books from a chat | The user's Nyshporka account and consent |
| [Local app](https://nyshporka.online/docs/install/) and its `nysh` command | The user's own scans, whole books, repeated searches | Installation by the user, several GB of space |
| Page text already on disk | One book, no further queries | `scripts/htr_search.py` |

Use a route that is already connected or installed. Otherwise use the public catalogue and offer setup once when it would help. The user adds the connector, signs in or creates the account, and installs programs. Never do these for them, and never ask for a password or key.

## 2. Before sending a name

The [privacy page](https://nyshporka.online/pryvatnist), read on 27 December 2026, says that queries:

- are stored for one year with the parsed names and results;
- are processed by outside language models, including servers in the United States;
- may be used, with the lines found, to train Nyshporka's own models.

Tell the user this once and get consent before the first name query. Send only historical names, places and years. Never send living people, people of `unknown` living status, family stories or private case files. A catalogue lookup by archival reference reveals less, so try it first.

## 3. Catalogue

Filters can go in the address: `repo` (such as `CDIAK`), `rik_vid` and `rik_do` (years), `zhanr` (such as `metric`), `konfesiia` (such as `pravoslavna`). Example: `https://nyshporka.online/supriaha?repo=CDIAK&zhanr=metric&rik_vid=1830&rik_do=1839`.

On a book card check the reference, villages, years, page count, reading model, source of the scans and licence. A book missing from the pool may still exist and be readable elsewhere.

## 4. Connector

1. Read the actual tool names and schemas first. They were not visible for this guide.
2. Prefer free actions: rereading results, earlier searches and the catalogue. A new search spends one query. Without a package the site gives starter queries, then one free query each Friday.
3. Put useful spellings in one request: Ukrainian, Russian and old orthography, cases, feminine form, Polish or Romanian. Add the village and years.
4. If a refinement costs more queries, relay the number and wait for the user's answer. Ask before creating a search profile, because it stays in the account.
5. Log every query with its scope and date, including empty results. Save each useful line with its reference and page. Register it through the manual form of `register_search.py`.

The connector cannot download book files. Do not work around limits, search in bulk or copy the pool.

## 5. Local app

Nyshporka removed its local MCP server in version 0.19. An agent uses the `nysh` command. Run it only where the user has installed it, and follow its own current help.

```sh
nysh share pull "ДАХмО 315-1-1234"            # is the book in the pool? shows its card
nysh search "Тестов" --case "ДАХмО 315-1-1234" --limit 0 --json > hits.json
python3 scripts/nyshporka.py --hits hits.json --query "Тестов"
python3 scripts/nyshporka.py --hits hits.json --query "Тестов" --manual > leads.json
python3 scripts/register_search.py --case-dir "/path/to/case" --input leads.json --research-goal "..."
```

- Adding `--take` to `share pull` downloads the text into the user's workspace. Ask first.
- Do not run `share push`, `share publish`, `note` uploads or `cloud go` without a separate explicit request. They publish the user's work or can cost money. A contribution grants the owner a permanent licence.
- `nysh share vyklyk poshuk.kliuchi` finds which pooled books contain a surname. Access depends on a package or contributions, and the project's own pages give different thresholds. Check what the account allows. Books marked `ne_prochytano` were not read by that call.

`scripts/nyshporka.py` works offline on a saved `--where decode` response. It never starts Nyshporka or contacts the site. It keeps the reference, page, line, neighbours and any second reading, and marks every row as a lead. Shell history and the saved files contain surnames, so keep them private.

## 6. Reading a result

- `ok: false` is a refusal, not zero hits. The helper stops on it.
- Read `warnings`, `stale` and `coverage` before the hits. Helper flags such as `partial_index`, `case_not_read`, `search_stopped`, `stale` or `nothing-searched` mean that a miss says little.
- `possibly-truncated` means more hits exist than were saved. Repeat with `--limit 0`.
- Report a miss with its denominator: spellings, books or runs, pages, date. Even a full search misses misread names. For the right village, read the pages.
- Open the original scan for each candidate and read the whole act: date, roles, village, neighbours. The machine text, the scan and any index of the same act are one evidence chain.

## 7. Page text already on disk

Reading folders hold one `.txt` file per page beside service JSON files. Pass only the text files, because `htr_search.py` reports the JSON files as errors:

```sh
python3 scripts/htr_search.py /path/to/reading/*.txt --term "Тестов|Тестова" --term "Марія|Марфа"
```

## 8. Rights

The [Supriaha terms](https://nyshporka.online/supriaha/umovy) allow search, reading and downloads for personal research. They prohibit bulk copying, building another database from the pool and training models on it without written permission. New texts are CC BY-NC-SA 4.0 by default and older ones may differ, so check the card. Scans keep the archive's own terms. The program is AGPL-3.0. This skill calls it and contains none of its code.

## 9. What was checked

On 27 December 2026 the project, connector, privacy, terms and catalogue pages were read through an automated reader, and version 0.66.1 (commit 7207be4) of the [source](https://github.com/SERGIUSH-UA/nyshporka) was read without running it. The connector was not connected, no name was searched and the helper was tested on synthetic responses that follow the source. If a real response fails, keep the file and record the hits by hand.
