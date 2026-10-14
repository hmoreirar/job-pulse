# Deploy (free tier)

JobPulse corre en un solo servicio web (FastAPI sirve la API y el frontend
estático) con PostgreSQL managed y el scraper como cron de GitHub Actions.

## Arquitectura

- **Render** (plan free): servicio web Docker desde la `Dockerfile` de la raíz.
  Sirve `/api/v1/*` y el `frontend/dist` compilado (mismo origen, sin CORS).
- **Neon** (plan free): PostgreSQL con autosuspend. `DATABASE_URL` con
  `sslmode=require` (la app lo añade si falta).
- **GitHub Actions**:
  - `scrape.yml`: cada 3 horas ejecuta el scraper (una corrida siembra el feed
    completo y desactiva las ofertas que ya no aparecen).
  - `backup.yml`: `pg_dump` semanal subido como artifact (14 días).
  - `health.yml`: probe diario a `/api/v1/health`; abre issue si falla.

## Pasos

1. **Base de datos**: crear proyecto Neon (plan free) y copiar la connection
   string (`postgres://...` o `postgresql://...` sirve tal cual).
2. **Servicio web**: conectar el repo en Render con `render.yaml` (Blueprint) o
   crear un Web Service tipo Docker con `dockerfilePath: ./Dockerfile`.
   Variables:
   - `DATABASE_URL`: connection string de Neon
   - `API_KEYS`: clave aleatoria para escrituras vía API (Render puede
     generarla con `generateValue`)
   - `ENVIRONMENT=production`, `STATIC_DIR=/app/static`
3. **Secrets de GitHub** (Settings → Secrets → Actions):
   - `DATABASE_URL`: misma connection string (la usan `scrape.yml` y
     `backup.yml`)
   - Variable `APP_URL`: URL pública del servicio (ej.
     `https://jobpulse.onrender.com`) — la usa `health.yml`.
4. **Primer backfill**: Actions → `Scrape` → *Run workflow*.
5. **Verificar**: abrir la URL, pestañas Ofertas y Estadísticas, y
   `/api/v1/health`.

## Notas

- Cold starts: Render duerme la instancia free (~1 min al despertar) y Neon
  autosuspenda la base (~segundos). Esperable en plan free.
- Cupo de Actions: el cron cada 3 horas consume ~480 min/mes (límite free:
  2000).
- Dominio propio: apuntar CNAME al servicio de Render; TLS lo gestiona Render.
- Upgrade de pago: cambiar plan en Render/Neon, sin cambios de código.

## Local (compose)

`docker compose up` levanta postgres + backend + frontend (nginx) + scraper en
loop. Para probar la imagen de deploy de un solo servicio:

```bash
docker build -t jobpulse .
docker run --rm -p 8000:8000 -e DATABASE_URL=... -e API_KEYS=... jobpulse
```
