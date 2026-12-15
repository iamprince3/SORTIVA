# Clean release-copy smoke test

Windows, Python 3.14 and Node 24. The staged source passed a separate 67-test rerun. JavaScript syntax passed and npm ci installed the lockfile dependencies without copying the original node_modules.

FastAPI TestClient mounted the actual release launcher. HTTP 200 with nonempty bodies: /, /control-room/main.js, /control-room/style.css, /three-build/three.module.js, /three-addons/controls/OrbitControls.js, /campus/state, /campus/geometry, /campus/workbook, and /operations-workbook (serves the packaged synthetic baseline). The live endpoint generated an on-demand workbook; the sample was checked against its exact source bytes. The only observed warning was a Starlette HTTPX TestClient deprecation. This check is separate from the browser gallery and native CODESYS provenance.
