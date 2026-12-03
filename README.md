# AI Usage Disclosure

Tool:
Claude, used through the claude.ai chat interface,
27 November – 3 December 2026.

How it was used:
- Planning: breaking the "main window shell & navigation" task into steps
  by comparing the design deck with the repository.
- Debugging: reading tracebacks and terminal output and identifying the
  cause (e.g. indentation errors, misspelled Qt names, a Qt/PipeWire audio
  issue, a background-thread UI bug).
- Aggregating relevant public documentation
- A majority of docstrings were auto generated via IntelliSense or CoPilot.
Claude had no access to the repository's write permissions. Every change
was applied, run, reviewed and committed by a team member.

## How we checked the AI's work
Every change was run in the app and checked with `ruff`, `black` and
`pytest`. Several AI suggestions were wrong or incomplete and were
corrected during testing, e.g. a test file that pytest never collected,
and a settings section name that Qt reserves (general).
