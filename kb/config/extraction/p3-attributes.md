# Kind `p3-attributes`: HCM Data Loader attribute tables (P3, HCM Data Loading Business Objects)

Read `kb/config/extraction/_common.md` first. Table `hdl_attributes`.

The page prints one or more tables whose first column names an HDL attribute. Header shapes:
`HCM Data Loader Attribute | Alternative User Key Attributes | Functional Description`,
`Attribute | Value`, `HCM Data Loader Attribute | Functional Description`,
`Attribute | Description`, `Attribute Name | Value`, `Attribute Name | Possible Values`,
`Attribute | What It's For`, `HCM Data Loader Attribute | UI Prompt | Functional Description`,
`Attribute | Description | Valid values | Business rules` and a few rarer ones.

One line per table row (not the header row):

| field | content |
|---|---|
| `object` | The business object (file discriminator) the table's attributes belong to, exactly as printed on this page: e.g. `These attributes are supplied against the CalculationCard file discriminator` gives `CalculationCard`; `Use the PayrollInterfaceInboundRecord discriminator` gives `PayrollInterfaceInboundRecord`; a `METADATA\|<Object>\|…` line printed with the table gives `<Object>`. A single word as printed (no spaces). `null` when this page prints no such name for the table. |
| `attribute` | The first column cell (the attribute name), e.g. `SourceSystemId`, `AssignmentId(SourceSystemId)`, `SourceSystemId / SourceSystemOwner`. Required. |
| `alt_user_keys` | The `Alternative User Key Attributes` cell, e.g. `CardSequence, AssignmentNumber, DirCardDefinitionName, LegislativeDataGroupName` or `N/A`. `null` when the table has no such column. |
| `description` | The `Functional Description`, `Description` or `What It's For` cell (all its lines joined with one space). |
| `value` | The `Value`, `Possible Values` or `Valid values` cell. |
| `extra` | Any other column as an object `{"<header as printed>": "<cell>"}` (e.g. `{"UI Prompt": "Card Sequence", "Business rules": "…"}`); omit when there is none. |

Rows:
- A row whose first cell is empty because it continues the last row of the previous page:
  skip it. A row cut at the bottom of the page: write only the part printed on this page.
- A table on this page whose first column is not an attribute name (e.g. a list of
  categories): skip that table. If no table on the page lists attributes: the empty line.

Example (p3-fahbo page 409):

    {"job_id": "p3-fahbo:409:p3-attributes", "section_id": "p3-fahbo#load-involuntary-deduction-cards-for-canada", "object": "CalculationCard", "attribute": "SourceSystemId", "alt_user_keys": "CardSequence, AssignmentNumber, DirCardDefinitionName, LegislativeDataGroupName", "description": "A unique identifier for the Involuntary Deductions calculation card. For new calculation card supply the source key attributes. You can also identify calculation cards with the user key attributes."}
    {"job_id": "p3-fahbo:409:p3-attributes", "section_id": "p3-fahbo#load-involuntary-deduction-cards-for-canada", "object": "CalculationCard", "attribute": "SourceSystemOwner", "alt_user_keys": "N/A", "description": "The name of the source system owner used to generate the source system ID."}
