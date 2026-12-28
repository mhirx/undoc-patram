# Undoc + Patram interactive demo

[Open the demo](https://mhirx.github.io/undoc-patram/) or [run the full app](https://github.com/mhirx/undoc-patram#-try-it).

The demo opens the saved Patram 1.5 readings from [the hackathon submission](https://github.com/mhirx/undoc-patram/tree/66d30b95152badeae19acdb5e60877e87461cc0e). Reviews and strict checks run in the browser. Reload to reset the session. Download results to keep a copy. The full app supports reading new PDFs.

The [Reserve Bank of India](https://www.rbi.org.in/) is the source of the 62 [original PDFs](pdf/README.md). The phone photos, faxes and stamped copies simulate damage for testing. This demo uses a limited set of circulars and may contain errors.

The code is MIT licensed. The rules.zip archive includes the Python rules and their browser adapter. The browser runtime uses [Pyodide 0.27.7](https://github.com/pyodide/pyodide/tree/0.27.7) under [MPL 2.0](runtime/LICENSE) and [Python](https://docs.python.org/3.12/license.html).
