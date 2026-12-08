# Hardware dimensions: where the numbers in `cadkit/fasteners.py` come from

Read when: a fit depends on a screw, nut, washer or bearing size, or a table in `fasteners.py` is changed.

The tables were read on 8 December 2026 from public web pages that reproduce the standards' tables. Nobody here has read the standards themselves, so every such number is "a copy of the table", one step from the source. The pages have typing errors (two are listed below); a number that matters should be checked on a real part. Sizes covered: M2, M2.5, M3, M4, M5, M6, M8.

| Table in `fasteners.py` | Standard | Page read | Notes |
| --- | --- | --- | --- |
| `HEADS["cap"]`, `SCREWS` | ISO 4762 | https://www.fasteners.eu/standards/ISO/4762/ | head diameter and height are the maxima; key; least socket depth |
| `HEADS["button"]` | ISO 7380-1 (2011) | https://www.fasteners.eu/standards/ISO/7380/ and https://fasten.it/en/norms/norm/din_en_iso_7380-1 | the standard starts at M3. M2 and M2.5 are from memory of sellers' drawings (`assumed`) |
| `HEADS["countersunk"]` | ISO 10642 (2020) | https://fasten.it/en/norms/norm/din_en_iso_10642 | `head_d` is the theoretical (sharp) diameter, `head_d_min` the least real one. DIN 7991 heads are smaller (6, 8, 10, 12, 16 for M3 to M8) and are not in the table |
| `HEADS["hex"]` | ISO 4017 | https://www.fasteners.eu/standards/ISO/4017/ | across corners is the least value for product grade A |
| `HEADS["set"]` | ISO 4026 | https://www.fasteners.eu/standards/ISO/4026/ | the page has two socket depths without saying which is which; the shallower is used |
| `SCREWS[...]["clear"]` | ISO 273, medium | https://www.albanycountyfasteners.com/media/6b/b8/g0/1764944339/clearance-hole-chart.pdf | the page calls the series close, normal, loose (H12, H13, H14); "normal" is taken as medium |
| `SCREWS[...]["pitch"]` | ISO 261 | https://en.wikipedia.org/wiki/ISO_metric_screw_thread | coarse pitch |
| `NUTS["hex"]` | ISO 4032 | https://www.fasteners.eu/standards/ISO/4032/ | height is the maximum |
| `NUTS["thin"]` | ISO 4035 | https://www.fasteners.eu/standards/ISO/4035/ | |
| `NUTS["nyloc"]` | DIN 985 | https://www.fasteners.eu/standards/DIN/985/ | the table starts at M3. M2 and M2.5 are from memory (`assumed`) |
| `NUTS["square"]` | DIN 562 | https://fasten.it/en/norms/norm/din_562 | |
| `WASHERS["plain"]` | ISO 7089 | https://www.fasteners.eu/standards/ISO/7089/ | the page gives least and greatest; thickness here is the middle, outside diameter the greatest |
| `WASHERS["large"]` | DIN 9021 | https://www.fasteners.eu/standards/ISO/7093/ | the page is titled ISO 7093 and its table says DIN 9021. No M2 on the page: M2 is from memory (`assumed`) |
| `BEARINGS` | DIN 625-1 | https://boltsparts.github.io/en/parts/standards/DIN625_1.html | 608, 625, 623; igus's table agrees. No bearing maker's page could be read |
| `DOWEL_CHAMFERS` | ISO 2338:1997 | https://cdn.standards.iteh.ai/samples/20001/5b26cece48c448b782c0de1eccb5b16c/ISO-2338-1997.pdf | the standard's own preview, table 1; the chamfer is marked "about" |

From memory, with no page read (`assumed` in the code): `PLASTIC_SCREWS` (pan head self-tapping screws: head 1.9 d across and 0.75 d high, pilot hole 0.8 d), `WOOD_SCREWS` (head twice the thread, 90 degrees), and the M2 and M2.5 rows named above.

Not data at all: the look of a heat-set insert in `cadkit.hardware` (where the knurled bands, the groove and the narrow end lie). Only its largest diameter and its length are the maker's. The same holds for the dome of a button head, the cross in a pan head, the races of a bearing and the shape of a rubber foot.

Errors seen on the pages, not copied: fasteners.eu gives the M5 pitch as 0.38 on its ISO 4017 page, and the M5 nut's corner size as 9.79 on its ISO 4035 page.
