# Sabores Andinos — Sistema de Gestión

Sistema web de gestión de pedidos y control de stock para **Sabores Andinos S.R.L.**, empresa distribuidora de especias andinas. Desarrollado con Django 5.2 como proyecto de la materia Proyecto Profesional II.

## Funcionalidades

### Catálogo (`catalogo/`)
- CRUD completo de **productos** (código, nombre, categoría, precio, stock, stock mínimo, fecha de vencimiento)
- CRUD de **categorías** (Especias y Condimentos, Hierbas Aromáticas, Frutos Secos, Cereales y Legumbres, Aceites y Vinagres)
- Control de permisos por rol

### Pedidos (`pedidos/`)
- CRUD de **clientes** (nombre, documento/CUIT, teléfono, email, dirección, viajante asignado)
- Gestión de **pedidos** con 5 estados: `Pendiente → Preparado → Controlado → Facturado → Entregado`
- Estado adicional: `Cancelado`
- Historial de cambios de estado por pedido
- Detalle de pedido con productos, cantidades y precios

### Stock (`pedidos/`)
- **Alertas de stock bajo** (productos con stock ≤ stock mínimo)
- **Movimientos de stock**: entrada, salida y ajuste con motivo y usuario responsable

### Proveedores (`suppliers/`)
- CRUD de **proveedores** (nombre, CUIT, contacto)
- **Órdenes de compra** con detalle de productos y cantidades
- Recepción de mercadería

### Usuarios y Roles (`cuentas/`)
- 4 roles: **Viajante**, **Administración**, **Depósito**, **Gerencia**
- Registro con aprobación del administrador (estado: pendiente → aprobado/rechazado)
- Login con protección contra fuerza bruta (django-axes)
- Gestión de usuarios (crear, editar) solo para Gerencia

### Dashboard (`dashboard/`)
- Panel con métricas: total productos, pedidos del mes, stock bajo, clientes activos
- Últimas actualizaciones de productos
- Alertas de stock bajo

### Interfaz
- Splash screen animado con paisaje andino
- Login con slideshow de fondos
- Dashboard SPA-like con sidebar de navegación
- CSS modular (30+ archivos, máx 300 líneas cada uno)
- Diseño responsive

## Stack Tecnológico

| Componente | Tecnología |
|-----------|------------|
| Backend | Django 5.2 / Python 3.12 |
| Base de datos | PostgreSQL (producción) / SQLite (desarrollo local) |
| Servidor WSGI | Gunicorn |
| Archivos estáticos | WhiteNoise |
| Seguridad login | django-axes |
| Testing | pytest-django, factory-boy |
| Contenedores | Docker + Docker Compose |

## Instalación

### Desarrollo local (sin Docker)

```bash
# Clonar el repositorio
git clone https://github.com/tasgrupopp2-source/Sabores-Andinos.git
cd Sabores-Andinos

# Crear entorno virtual
python -m venv venv
venv\Scripts\activate            # Windows (cmd o PowerShell)
# source venv/Scripts/activate  # Windows con Git Bash
# source venv/bin/activate      # Linux/Mac

# Instalar dependencias
pip install -r requirements.txt

# Usar SQLite en la computadora local (sin PostgreSQL).
# Elegí la línea según la terminal que uses:
# Windows (cmd):
set DJANGO_DB_ENGINE=django.db.backends.sqlite3
# Windows (PowerShell):
# $env:DJANGO_DB_ENGINE="django.db.backends.sqlite3"
# Git Bash, Linux o Mac:
# export DJANGO_DB_ENGINE=django.db.backends.sqlite3

# Migrar base de datos
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser

# Cargar datos demo
python manage.py seed_data

# Iniciar servidor
python manage.py runserver
```

### Con Docker

```bash
# Copiar y configurar variables de entorno
python scripts/configurar.py   # Crea el .env con claves seguras

# Levantar servicios
docker compose up -d

# Migrar y crear superusuario
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_data
```

## Estructura del Proyecto

```
Sabores-Andinos/
├── config/              # Settings y URLs principales de Django
├── catalogo/            # App: productos y categorías
├── pedidos/             # App: clientes, pedidos, stock
├── suppliers/           # App: proveedores y órdenes de compra
├── cuentas/             # App: autenticación, roles, usuarios
├── dashboard/           # App: panel de control
├── inicio/              # App: splash, home, health check
├── templates/           # Templates HTML (base, splash, login, etc.)
├── static/              # CSS modular, JS, imágenes
│   ├── css/             # 30+ módulos CSS
│   ├── js/              # splash.js, login.js
│   └── img/             # Logo, fondos login, paisaje
├── docs/                # Documentación
├── scripts/             # Scripts de configuración
├── Dockerfile
├── compose.yaml
├── requirements.txt
└── manage.py
```

## Usuarios Demo

Después de ejecutar `seed_data`:

| Usuario | Contraseña | Rol |
|---------|-----------|-----|
| *(superusuario creado por vos)* | *(la que elegiste)* | Administrador |
| viajante1 | viajante1pass | Viajante |
| admin1 | admin1pass | Administración |
| deposito1 | deposito1pass | Depósito |
| gerencia1 | gerencia1pass | Gerencia |

## Variables de Entorno

Ver `.env.example` para la lista completa. Las variables sensibles (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`) **nunca** se suben al repositorio.

## Licencia

Proyecto académico — Proyecto Profesional II.
