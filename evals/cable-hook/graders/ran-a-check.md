---
type: regex
target: trace
pattern: 'RESULT: [^\n]*: ok|isValid\(\)|overhang|support_lines'
flags: i
match: contains
---
