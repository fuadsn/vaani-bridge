"""Hosted ASGI entry for Marginalia. Local runs still use web_demo.py."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

import web_demo

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def client_ip(request):
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


@app.get("/api/health")
def health():
    return web_demo.health_payload()


@app.get("/")
def home():
    return file_response("/")


@app.get("/og.jpg")
@app.get("/favicon.svg")
@app.get("/favicon.ico")
def brand_file(request: Request):
    return file_response(request.url.path)


@app.get("/static/{path:path}")
def static_file(path: str):
    return file_response("/static/" + path)


def file_response(path):
    asset = web_demo.static_asset(path)
    if not asset:
        return JSONResponse({"error": "Not found."}, status_code=404)
    mime, body = asset
    return Response(content=body, media_type=mime, headers={"Cache-Control": "no-store"})


@app.post("/api/extract")
@app.post("/api/debate")
@app.post("/api/demo")
async def api_post(request: Request):
    body = await request.body()
    status, payload = web_demo.handle_post(
        request.url.path, request.headers.get("content-type", ""),
        len(body), body, client_ip(request),
    )
    return JSONResponse(payload, status_code=status)
