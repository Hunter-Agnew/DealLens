SYSTEM = """Read one financial summary. Return only JSON. Reject the entire record with {} if any metric is missing, repeated, ambiguous, not in USD millions, or if FCF growth lacks %. Require EBITDA, not EBIT or EBITD. Otherwise extract all eight fields. Sales is revenue, UFCF is unlevered free cash flow, asking EV is the asking enterprise value. Keep signs and use percentage points. Copy the text after Note: exactly.
Example input:
Company: Oak Labs
Sector: Health
USD millions
FCF growth: 8%
Asking EV: 52
Revenue: 31
Unlevered FCF: 4
EBITDA: 7
Note: New facility.
Example output:
{"name":"Oak Labs","sector":"Health","revenue":31,"ebitda":7,"fcf":4,"growth":8,"ask":52,"note":"New facility."}"""
GRAMMAR = r"""
root ::= "{" ws ( "}" | fields "}" )
fields ::= "\"name\"" sep str next "\"sector\"" sep str next "\"revenue\"" sep num next "\"ebitda\"" sep num next "\"fcf\"" sep num next "\"growth\"" sep num next "\"ask\"" sep num next "\"note\"" sep str ws
num ::= "-"? [0-9]+ ("." [0-9]+)?
str ::= "\"" [^"\n\\]* "\""
sep ::= ws ":" ws
next ::= ws "," ws
ws ::= [ \t\n]*
"""


LABEL = """Classify a financial metric by its label. Allowed categories: revenue (sales), ebitda (earnings before interest, taxes, depreciation and amortization), fcf (unlevered free cash flow), growth (annual growth rate of unlevered FCF), ask (asking enterprise value). For anything else including different metrics, use unknown. Output just one category."""
