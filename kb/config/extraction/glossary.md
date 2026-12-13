# Kind `glossary`: glossary pages the code parser could not read

Read `kb/config/extraction/_common.md` first. Table `glossary`.

The page is a glossary page whose layout the parser rejects (an example table inside a
definition, notes, lists). Write one line per glossary entry whose term is printed on this
page:

| field | content |
|---|---|
| `term` | The term line, e.g. `Current Period of Service`. Required. |
| `definition` | The definition text printed on this page below the term, all lines joined with one space. When an example table (rows of dates and values) or a note interrupts it, the definition is only the continuous text from the term down to that table. Required. |

Text at the top of the page that continues a definition from the previous page (no term
printed above it): skip it. A definition that continues on the next page: only the part
printed on this page.
