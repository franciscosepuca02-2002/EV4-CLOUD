# Documentación Técnica — Sistema de Ventas Online + Auditoría (Evaluación 4)


> Plataforma de e-commerce en microservicios sobre AWS, con módulo de auditoría y monitoreo en tiempo real, dominio propio con HTTPS y CI/CD automatizado.
>
> **Región AWS:** `us-east-2` (Ohio) · **Excepción:** el certificado de CloudFront vive en `us-east-1`.
> **Repositorio:** `github.com/franciscosepuca02-2002/EV4-CLOUD`

---

## 1. URLs en producción

| Componente | URL | Servicio |
|---|---|---|
| Frontend (SPA) | https://ucmtesting.online · https://www.ucmtesting.online | S3 + CloudFront |
| API (backend) | https://api.ucmtesting.online | ALB → ECS Fargate |
| Dashboard de auditoría | https://dashboard.ucmtesting.online | ALB → ECS Fargate |

Todo el tráfico va por **HTTPS** (HTTP redirige a HTTPS con código 301). Certificados gestionados por **AWS Certificate Manager (ACM)**.

---

## 2. Arquitectura

```
                                   Internet
                                      │
        ┌─────────────────────────────┼───────────────────────────────┐
        │                             │                               │
  ucmtesting.online          api.ucmtesting.online          dashboard.ucmtesting.online
        │                             │                               │
   CloudFront (OAC)              ALB (HTTPS:443 / ACM)           ALB (mismo, host-based)
        │                    ┌────────┴─────────┐                      │
   S3 (Angular, privado)     │                  │                 ECS: dashboard
                       ECS: backend (FastAPI)    │
                             │  │  │             └──► ECS: pagos (Mercado Pago)
                             │  │  └──► ECS: auditoría ──► DynamoDB (AuditoriaEventos)
                             │  └─────► EC2: notificaciones (Gmail SMTP + Twilio)
                             └────────► RDS PostgreSQL  ·  S3 (archivos de usuario)
```

Comunicación interna entre microservicios (backend → auditoría/pagos) mediante **ECS Service Connect** (namespace `ventas` en AWS Cloud Map): `http://auditoria:8000`, `http://pagos:8002`.

### 2.1 Componentes y servicios AWS

| Componente | Servicio AWS | Capa gratuita |
|---|---|---|
| Frontend Angular (SPA) | **S3 + CloudFront** (OAC) | S3 5 GB / CloudFront 1 TB |
| Backend, Pagos, Auditoría, Dashboard | **ECS Fargate** (1 cluster `ventas-cluster`) | ❌ (costo bajo) |
| Notificaciones | **EC2** t3.micro + Docker | ✅ 750 h/mes |
| Base de datos relacional | **RDS PostgreSQL** db.t3.micro (`ventas-db`) | ✅ 750 h/mes |
| Eventos de auditoría | **DynamoDB** (`AuditoriaEventos`, on-demand) | ✅ 25 GB permanente |
| Imágenes de contenedor | **ECR** (5 repos) | ✅ 500 MB privado |
| Balanceo de carga | **Application Load Balancer** (`ventas-alb`) | ❌ |
| DNS + HTTPS | **Route 53** (zona `ucmtesting.online`) + **ACM** | Zona $0,50/mes; HTTPS gratis |
| CI/CD | **GitHub Actions** → ECR + ECS | — |

---

## 3. Microservicios

| Servicio | Runtime | Puerto | Responsabilidad |
|---|---|---|---|
| **backend** | FastAPI | 8000 | Usuarios, productos, carrito, compras, archivos; orquesta auditoría, pagos y notificaciones |
| **auditoria** | FastAPI | 8000 | Registra y consulta eventos en DynamoDB (GSI por tipo y por usuario) |
| **dashboard** | FastAPI + Jinja2 | 8000 | Interfaz web que consume auditoría (tabla + filtros + estadísticas) |
| **pagos** | FastAPI | 8002 | Procesa pagos con tarjeta vía Mercado Pago (tokenización + cobro) |
| **notificaciones** | FastAPI | 8000 | Correo (Gmail SMTP) y SMS/WhatsApp (Twilio) — corre en **EC2** |
| **frontend** | Angular 21 (SPA) | — | Catálogo, carrito, login/registro/validación, checkout, pago, archivos, mis compras |

Los 9 tipos de evento de auditoría: `registro_usuario`, `inicio_sesion`, `cierre_sesion`, `compra`, `pago`, `carga_archivo`, `validacion_cuenta`, `error`, `accion_admin`.

---

## 4. Justificación de decisiones técnicas

- **Frontend en S3 + CloudFront:** hosting estático de bajo costo, CDN global, HTTPS gratis con ACM, bucket **privado** (acceso solo vía CloudFront con Origin Access Control). Coincide con el diagrama de la pauta.
- **Backend/Pagos/Auditoría/Dashboard en ECS Fargate:** cumple "arquitectura basada en contenedores", separación por responsabilidad y escalabilidad sin administrar servidores. **Dashboard = Opción B** (contenedor nuevo en el cluster ECS existente) porque reutiliza infraestructura y evita el costo del control plane de EKS (~$73/mes).
- **Notificaciones en EC2:** exigido explícitamente por la pauta; se ejecuta como contenedor Docker dentro de la instancia.
- **Correos por Gmail SMTP** (no Amazon SES): indicación del profesor.
- **DynamoDB para auditoría:** NoSQL ideal para alto volumen de eventos *append-only*; consultas por tipo/usuario/fecha mediante índices secundarios globales (GSI `tipo-fecha-index`, `usuario-fecha-index`); capa gratuita permanente.
- **S3 Alternativa B (un bucket, carpeta por usuario `usuarios/{email}/`):** simplifica permisos IAM, evita el límite de buckets por cuenta y facilita el control de cuota (2 GB por usuario) sumando el tamaño de objetos bajo su prefijo. Archivos privados servidos por **URLs prefirmadas**.
- **Route 53 + registros ALIAS al ALB/CloudFront:** las consultas ALIAS hacia recursos AWS no se cobran; solo se paga la zona ($0,50/mes). Dominio comprado en GoDaddy y **delegado** a Route 53.
- **Service Connect (Cloud Map)** para el descubrimiento interno de servicios por nombre corto, sin exponer los microservicios internos (auditoría, pagos) al balanceador.

---

## 5. Seguridad

### 5.1 Controles implementados
- **HTTPS end-to-end** con certificados ACM (ALB en us-east-2, CloudFront en us-east-1); HTTP redirige a HTTPS.
- **Security groups** con principio de mínimo privilegio:
  - `alb-sg`: entrada 80/443 desde Internet (única puerta pública).
  - `ecs-sg`: 8000-8002 solo desde `alb-sg` (ALB) y desde sí mismo (Service Connect).
  - `rds-sg`: 5432 solo desde `ecs-sg`.
  - `notif-sg` (EC2): 8000 desde `ecs-sg`, SSH 22 solo desde IP del operador.
- **RDS no público** (accesible solo dentro de la VPC).
- **Bucket del frontend privado** + Origin Access Control (solo la distribución CloudFront puede leerlo).
- **Roles IAM por tarea (task roles):** `auditoriaTaskRole` (DynamoDB), `backendTaskRole` (S3); `ecsTaskExecutionRole` para pull de ECR y logs. Las tareas NO usan access keys.
- **EC2 con instance role** `EC2-ECR-Access` (solo lectura de ECR).
- **Autenticación JWT** en el backend; contraseñas con hash (bcrypt).
- **Secretos** (passwords, tokens, app password) en variables de entorno de las task definitions y en archivos `.env` **excluidos de git** (`.gitignore`). No se versionan credenciales.

### 5.2 Modelo de responsabilidad compartida
| Responsabilidad de **AWS** (*de* la nube) | Responsabilidad **nuestra** (*en* la nube) |
|---|---|
| Hardware, red física, hipervisor | Configuración de IAM, roles y políticas |
| Disponibilidad de las regiones/AZ | Reglas de security groups y VPC |
| Parches del plano de control gestionado (Fargate, RDS engine host) | Cifrado en tránsito (HTTPS) y gestión de secretos |
| Seguridad física de los datacenters | Parches del SO de la **EC2** de notificaciones |
| Infraestructura de S3/DynamoDB/ALB | Lógica de la aplicación, validación de datos, autenticación |

---

## 6. Marco de Buena Arquitectura (Well-Architected)

- **Excelencia operativa:** despliegue automatizado (CI/CD con GitHub Actions), logs centralizados en **CloudWatch** (`/ecs/*`), infraestructura reproducible desde el repo.
- **Seguridad:** HTTPS/ACM, security groups mínimos, roles IAM por tarea, RDS y bucket privados, JWT, secretos fuera del código.
- **Fiabilidad:** **alta disponibilidad multi-AZ** (ALB + tareas en ≥2 subredes), health checks en los target groups, `desired count ≥ 1`, reinicio automático de tareas por ECS.
- **Eficiencia del rendimiento:** **auto scaling** de ECS (target tracking sobre CPU 70%, min 1 / max 4), CloudFront como CDN, DynamoDB on-demand.
- **Optimización de costos:** Fargate en tamaño mínimo (0.25 vCPU / 0.5 GB), uso de capa gratuita (EC2, RDS, DynamoDB, S3, ECR), registros ALIAS sin costo, estrategia de *teardown* tras la demo.
- **Sostenibilidad:** recursos serverless/gestionados que escalan a la baja y se eliminan cuando no se usan.

---

## 7. Integración y despliegue continuo (CI/CD)

Pipeline en `.github/workflows/deploy.yml`, disparado con cada `push` a `main`:

1. **`build-and-push`** — construye las 5 imágenes y las publica en ECR.
2. **`deploy-ecs`** — `aws ecs update-service --force-new-deployment` para backend, pagos, auditoría y dashboard (conserva la revisión de task definition con sus variables).

El microservicio de **notificaciones** (EC2) se redespliega manualmente por SSH (el `notif-sg` no permite acceso desde los runners de GitHub). Credenciales del pipeline en **GitHub Secrets** (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ACCOUNT_ID`).

> Buena práctica futura: reemplazar las access keys por **OIDC** con un rol IAM federado.

---

## 8. Flujos funcionales verificados

| Flujo | Evidencia |
|---|---|
| Registro + validación por código | Correo (Gmail) con código + eventos `registro_usuario` / `validacion_cuenta` |
| Login / logout | Eventos `inicio_sesion` / `cierre_sesion` |
| Compra (checkout) | Orden creada + evento `compra` (el correo de detalle se envía al confirmar el pago) |
| Carga de archivos | Objeto en S3 + **WhatsApp** (Twilio) con espacio usado/disponible + evento `carga_archivo` |
| Dashboard | Tabla de eventos en tiempo real con filtros por tipo y usuario |
| Auto scaling / balanceo | Tareas ECS en ≥2 AZ, targets *healthy* en el ALB |
| CI/CD | `push` a `main` → pipeline verde → nueva imagen + redeploy |

> Para probar notificaciones: el número de WhatsApp debe **unirse al sandbox de Twilio** (`join <palabra>` al +14155238886), limitación del plan trial de Twilio.

---

## 9. Estado de integración de pagos (Mercado Pago)

La integración de pago con tarjeta está **implementada y completa**: el backend recibe los datos, el microservicio de pagos **tokeniza la tarjeta y solicita el cobro a la API de Mercado Pago** (`/v1/card_tokens` y `/v1/payments`), y el resultado se registra como transacción + evento `pago` + correo con detalle.

**Limitación externa conocida:** el cobro efectivo requiere **credenciales de Mercado Pago que generen tokens en modo de prueba** (`live_mode: false`). Las credenciales disponibles de la cuenta (Chile/MLC) generan tokens `live_mode: true`, y la API responde `401 – Unauthorized use of live credentials`. Es un tema de *onboarding* de la pasarela de pago (separación de entornos test/producción de Mercado Pago), **ajeno a la arquitectura**: el sistema alcanza correctamente a Mercado Pago y procesa su respuesta. Con credenciales de un vendedor de prueba en modo sandbox, el flujo queda operativo sin cambios de código.

---

## 10. Estructura del repositorio

```
EV4-CLOUD/
├── frontend/            # Angular 21 (SPA)
├── backend/             # FastAPI: usuarios, productos, carrito, compras, pagos, archivos, auditoría
├── auditoria/           # FastAPI → DynamoDB
├── dashboard/           # FastAPI + Jinja2 (Opción B)
├── pagos/               # FastAPI → Mercado Pago
├── notificaciones/      # FastAPI: Gmail SMTP + Twilio (EC2)
├── .github/workflows/   # CI/CD (deploy.yml)
├── docker-compose.yml   # pruebas locales
└── DOCUMENTACION.md     # este documento
```

Cada servicio incluye su `Dockerfile`, `requirements.txt` y `.env.example`. Los `.env` reales (con credenciales) están **excluidos de git**.

---

## 11. Control de costos y teardown

Recursos que facturan: **ALB**, **Fargate**, **zona Route 53** y el **dominio**. Estrategia: levantar la infraestructura para la demo y **eliminarla después**. Orden de teardown:

1. ECS: servicios a `desired = 0` → eliminar servicios → eliminar cluster.
2. EC2: terminar `notificaciones-ec2`.
3. ALB y target groups.
4. CloudFront: *disable* → *delete*.
5. RDS: eliminar `ventas-db`.
6. DynamoDB: eliminar `AuditoriaEventos`.
7. S3: vaciar y eliminar buckets.
8. ECR: eliminar repositorios.
9. Route 53: eliminar la *hosted zone* (sigue cobrando $0,50/mes si se deja).
10. Revisar **Billing** para confirmar que no queda nada activo.

> Recomendación de seguridad: **rotar las access keys** de AWS antes de la entrega final y actualizar el secreto correspondiente en GitHub.
