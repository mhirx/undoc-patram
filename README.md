# Undoc + Patram interactive demo

[Open the demo](https://mhirx.github.io/undoc-patram/) or [run the full app](https://github.com/mhirx/undoc-patram#-try-it).

The demo opens the saved Patram 1.5 readings from [the hackathon submission](https://github.com/mhirx/undoc-patram/tree/66d30b95152badeae19acdb5e60877e87461cc0e). Reviews and strict checks run in the browser. Reload to reset the session. Download results to keep a copy. To read new PDFs, download the [browser-compatible model notebook](https://mhirx.github.io/undoc-patram/undoc-model.ipynb?v=827edd4f771b) and [follow the connection instructions](https://mhirx.github.io/undoc-patram/#/kaggle). Only the Patram reader runs on Kaggle. Undoc calls the reader directly from this tab and checks its raw answers locally. This notebook allows browser requests from https://mhirx.github.io and includes the follow-up questions for the browser. The same notebook is available on [main](https://github.com/mhirx/undoc-patram/blob/main/kaggle/undoc-model.ipynb).

Keep the step 2 link private. The browser sends its key as an X-Undoc-Key header only to the selected model session. Never publish the notebook with its private output. Disconnecting stops browser requests. Stop the GPU separately in Kaggle.

The [Reserve Bank of India](https://www.rbi.org.in/) is the source of the 62 [original PDFs](pdf/README.md). The phone photos, faxes and stamped copies simulate damage for testing. This demo uses a limited set of circulars and may contain errors.

The code is MIT licensed. The rules-live.zip archive includes the Python rules and their browser adapter. The browser runtime uses [Pyodide 0.27.7](https://github.com/pyodide/pyodide/tree/0.27.7) under [MPL 2.0](runtime/LICENSE) and [Python](https://docs.python.org/3.12/license.html).
