# EV4-CLOUD — Sistema de Ventas Online + Auditoría (Cloud Computing UCM)

Arquitectura de microservicios en contenedores, desplegable en AWS (ECS Fargate + EC2),
con módulo de auditoría/monitoreo (DynamoDB) y dominio propio `ucmtesting.online`.

> La guía completa de despliegue en AWS (rutas exactas de consola, Route 53, ECS, etc.)
> está en `GUIA_EVALUACION_4.md` (carpeta de la evaluación).

## Microservicios

| Servicio | Tecnología | Puerto | Despliegue | Función |
|---|---|---|---|---|
| `backend` | FastAPI + SQLAlchemy | 8000 | ECS Fargate | API principal: usuarios, productos, carrito, compras, pagos, archivos |
| `pagos` | FastAPI + Mercado Pago | 8002 | ECS Fargate | Procesamiento de pagos con tarjeta (código base del profesor) |
| `auditoria` | FastAPI + DynamoDB | 8000 | ECS Fargate | Registro/consulta de eventos del sistema |
| `dashboard` | FastAPI + Jinja2 | 8000 | ECS Fargate (Opción B) | Visualización de eventos con filtros |
| `notificaciones` | FastAPI + Gmail SMTP + Twilio | 8000 | EC2 (Docker) | Correos, SMS y WhatsApp |
| `frontend` | Angular | — | S3 + CloudFront | Interfaz de usuario (pendiente de generar con `ng new`) |

## Eventos de auditoría registrados
`registro_usuario`, `inicio_sesion`, `cierre_sesion`, `compra`, `pago`,
`carga_archivo`, `validacion_cuenta`, `error`, `accion_admin`.
Cada evento guarda: fecha/hora (UTC), usuario, tipo, descripción e IP.

## Pruebas locales

```bash
cp .env.example .env      # completa credenciales (AWS, MP, Gmail, Twilio)
docker compose up --build
```

- Backend (Swagger): http://localhost:8001/docs
- Pagos: http://localhost:8002/docs
- Auditoría: http://localhost:8003/docs
- Dashboard: http://localhost:8004
- Notificaciones: http://localhost:8005/docs

> Nota: `auditoria` escribe en **DynamoDB real** (necesita la tabla `AuditoriaEventos`
> creada en AWS con sus GSI y credenciales en `.env`). Ver §4.4 de la guía.

### Usuario administrador por defecto (seed)
- email: `admin@ucmtesting.online`
- password: `Admin1234`

## Flujo de una prueba end-to-end
1. `POST /usuarios/registro` → llega correo con código.
2. `POST /usuarios/validar` con el código → cuenta activa.
3. `POST /usuarios/login` → token JWT.
4. `POST /carrito` (agrega productos) → `POST /compras/checkout` → correo de compra.
5. `POST /pagos/tarjeta` (tarjeta de prueba MP) → correo de pago.
6. `POST /archivos` (subir archivo) → WhatsApp/SMS con espacio usado/disponible.
7. Ver todo en el **dashboard** (`/`), filtrando por tipo/usuario.

### Tarjetas de prueba Mercado Pago
- Aprobada (Mastercard): `5031 7557 3453 0604`, CVV `123`, venc. `11/30`, titular `APRO`.
- Rechazada: usa titular `OTHE`.

## CI/CD
`.github/workflows/deploy.yml`: build → push a ECR → `force-new-deployment` en ECS →
deploy por SSH en la EC2. Requiere estos *secrets* en GitHub:
`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ACCOUNT_ID`, `EC2_HOST`, `EC2_SSH_KEY`.
