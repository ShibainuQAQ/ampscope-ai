from pathlib import Path

backend = Path(SPECPATH)

# PyInstaller hooks collect the installed NumPy and SciPy binary dependencies.
analysis = Analysis(
    [str(backend / "launcher.py")],
    pathex=[str(backend)],
    datas=[
        (str(backend / "app" / "static"), "app/static"),
        (str(backend / "seed_data"), "seed_data"),
    ],
    hiddenimports=[
        "pyvisa.ctwrapper",
        "fastapi.staticfiles",
        "python_multipart.multipart",
        "uvicorn.lifespan.on",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols.http.h11_impl",
    ],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    name="ampscope-ai",
    console=False,
    icon=str(backend / "ampscope.ico"),
    upx=False,
)

