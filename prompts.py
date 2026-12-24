"""The questions sent to Patram 1.5. VERSION changes whenever a question changes."""
VERSION = "v4"

HEADER = """This is the top of the first page of an RBI circular. Return only JSON with these keys:
rbi_number, reference_number, issue_date

Copy each value letter by letter, exactly as printed. If you cannot read a value clearly, write "not stated"."""

FIELDS = """Read this page of an RBI circular. Return only JSON with these keys:
rbi_number, reference_number, issue_date, subject, applies_to, amends, replaces, replaces_line, start_date, start_line

Rules:
- Copy every value exactly as printed, including dates.
- applies_to: the type of bank or company that must follow it.
- amends: the earlier Direction or circular it modifies. If a document is only mentioned, do not list it.
- replaces: fill this in only if the page says an earlier Direction or circular is superseded, repealed or withdrawn. Never repeat the document from "amends".
- replaces_line: the exact sentence that says so.
- start_date: when the rules take effect, not the issue date. Write "immediate" only if a sentence says they take effect immediately or from the date of issue.
- start_line: the exact sentence that gives the start date.
- If a value is not on this page, write "not stated". Do not guess."""

START = """Read this page of an RBI circular. Does any sentence on it say when the circular comes into force or takes effect?
Return only JSON: {"start_line": "", "start_date": ""}

Rules:
- start_line: copy that sentence exactly.
- start_date: the date in that sentence, or "immediate" if it says immediately or from the date of issue.
- If no sentence says it, write "not stated" for both. Do not guess."""

CHANGES = """Read this page of an RBI circular. List every change it makes to an earlier Direction.
Return only JSON:
{"changes": [{"where": "", "action": "", "order_line": "", "new_text": ""}]}

Rules:
- List a change only if the page orders it, with words such as "shall be inserted", "shall be substituted", "shall be modified" or "shall be deleted".
- where: the paragraph, table, chapter or annex number, exactly as printed.
- action: "inserted", "replaced" or "deleted".
- order_line: copy the exact words that order the change, including the paragraph number.
- new_text: copy the first sentence of the new wording exactly. Leave it empty if deleted.
- If the page orders no change, return an empty list. Do not guess."""

def across(question):          # the same question for a picture that shows a page break
    return question.replace("Read this page of an RBI circular.", "This picture shows the bottom of one page and the top of the next page of an RBI circular.") \
                   .replace("on this page", "in this picture").replace("the page", "the picture")

# name: (question, longest answer in tokens)
PROMPTS = {"header": (HEADER, 200), "fields": (FIELDS, 900), "start": (START, 300), "start_across": (across(START), 300),
           "changes": (CHANGES, 2500), "changes_across": (across(CHANGES), 1500)}
