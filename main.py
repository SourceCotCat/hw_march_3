import json
from aiohttp import web
from sqlalchemy import select
from database import init_db, AsyncSessionLocal
from models import Advertisement


# ── helpers ──────────────────────────────────────────────────────────────────

def json_response(data, status=200):
    return web.Response(
        text=json.dumps(data, ensure_ascii=False),
        status=status,
        content_type='application/json'
    )


async def get_ad_or_404(session, ad_id: int) -> Advertisement:
    result = await session.execute(
        select(Advertisement).where(Advertisement.id == ad_id)
    )
    ad = result.scalar_one_or_none()
    if ad is None:
        raise web.HTTPNotFound(
            text=json.dumps({'error': f'Advertisement {ad_id} not found'}),
            content_type='application/json'
        )
    return ad


# ── handlers ─────────────────────────────────────────────────────────────────

async def create_advertisement(request: web.Request) -> web.Response:
    """POST /api/advertisements — создать объявление."""
    try:
        data = await request.json()
    except Exception:
        return json_response({'error': 'Invalid JSON body'}, 400)

    required = ('title', 'description', 'owner')
    missing = [f for f in required if f not in data]
    if missing:
        return json_response(
            {'error': f'Missing required fields: {", ".join(missing)}'}, 400
        )

    async with AsyncSessionLocal() as session:
        ad = Advertisement(
            title=data['title'],
            description=data['description'],
            owner=data['owner']
        )
        session.add(ad)
        await session.commit()
        await session.refresh(ad)
        return json_response(ad.to_dict(), 201)


async def get_advertisement(request: web.Request) -> web.Response:
    """GET /api/advertisements/{id} — получить объявление."""
    ad_id = int(request.match_info['ad_id'])
    async with AsyncSessionLocal() as session:
        ad = await get_ad_or_404(session, ad_id)
        return json_response(ad.to_dict())


async def update_advertisement(request: web.Request) -> web.Response:
    """PUT /api/advertisements/{id} — обновить объявление."""
    ad_id = int(request.match_info['ad_id'])

    try:
        data = await request.json()
    except Exception:
        return json_response({'error': 'Invalid JSON body'}, 400)

    async with AsyncSessionLocal() as session:
        ad = await get_ad_or_404(session, ad_id)

        for field in ('title', 'description', 'owner'):
            if field in data:
                setattr(ad, field, data[field])

        await session.commit()
        await session.refresh(ad)
        return json_response(ad.to_dict())


async def delete_advertisement(request: web.Request) -> web.Response:
    """DELETE /api/advertisements/{id} — удалить объявление."""
    ad_id = int(request.match_info['ad_id'])
    async with AsyncSessionLocal() as session:
        ad = await get_ad_or_404(session, ad_id)
        await session.delete(ad)
        await session.commit()
        return json_response({'message': 'Advertisement deleted successfully'})


async def get_all_advertisements(request: web.Request) -> web.Response:
    """GET /api/advertisements — список всех объявлений."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Advertisement))
        ads = result.scalars().all()
        return json_response([ad.to_dict() for ad in ads])


# ── app factory ───────────────────────────────────────────────────────────────

async def on_startup(app: web.Application):
    await init_db()


def create_app() -> web.Application:
    app = web.Application()
    app.on_startup.append(on_startup)

    app.router.add_post('/api/advertisements', create_advertisement)
    app.router.add_get('/api/advertisements', get_all_advertisements)
    app.router.add_get('/api/advertisements/{ad_id}', get_advertisement)
    app.router.add_put('/api/advertisements/{ad_id}', update_advertisement)
    app.router.add_delete('/api/advertisements/{ad_id}', delete_advertisement)

    return app


if __name__ == '__main__':
    web.run_app(create_app(), host='0.0.0.0', port=8080)