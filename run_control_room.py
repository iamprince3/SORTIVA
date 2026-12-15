from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from backend.campus.server import create_app
ROOT=Path(__file__).resolve().parent

def build_app():
    app=create_app();three=ROOT/'frontend'/'node_modules'/'three';ui=ROOT/'frontend'/'control_room'
    required=[ui/'index.html',three/'build'/'three.module.js',three/'build'/'three.core.js',three/'examples'/'jsm'/'controls'/'OrbitControls.js']
    for p in required:
        if not p.is_file():raise RuntimeError(f'Missing local asset: {p}. Run npm ci --prefix frontend from the repository root.')
    @app.get('/',include_in_schema=False)
    def index():return FileResponse(ui/'index.html')
    app.mount('/control-room',StaticFiles(directory=ui),name='control-room')
    app.mount('/three-build',StaticFiles(directory=three/'build'),name='three-build')
    app.mount('/three-addons',StaticFiles(directory=three/'examples'/'jsm'),name='three-addons')
    @app.get('/operations-workbook',include_in_schema=False)
    def workbook():return FileResponse(ROOT/'excel'/'SORTIVA_Operations.xlsx',filename='SORTIVA_Operations.xlsx')
    return app
if __name__=='__main__':uvicorn.run(build_app(),host='127.0.0.1',port=8003,workers=1)
