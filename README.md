# Sabor Andino — Sistema de Gestión de Pedidos y Control de Stock

Sistema web para **Sabor Andino S.R.L.**, distribuidora de especias, hierbas y productos regionales de Salta. Lo desarrolló el Grupo 3 en la materia **Práctica Profesional II** de la Tecnicatura Superior en Análisis de Sistemas Informáticos (Instituto Superior del Milagro N.º 8207), ciclo lectivo 2026.

## Integrantes

| Integrante | Rol Scrum |
|---|---|
| Aguirre, Pablo | Product Owner |
| Flores, Leandro | Scrum Master |
| Arias, Luján | Equipo de Desarrollo |
| Bazán, Matías | Equipo de Desarrollo |
| Castillo, Nahuel | Equipo de Desarrollo |
| Olmos, Marlon | Equipo de Desarrollo |
| Quipildor, Fanny | Equipo de Desarrollo |
| Sardina, Gisela | Equipo de Desarrollo |

Docente: Lic. Adrián Aguirre.

## Qué hace el sistema

### Productos y categorías (`catalogo/`)
- Alta, edición y consulta de productos: código, nombre, categoría, precio, stock, stock mínimo y fecha de vencimiento.
- El catálogo muestra solo los productos activos. Los dados de baja se ven con el filtro "Inactivos".
- La baja de un producto es lógica: queda inactivo y se conserva su historial.
- Alta, edición y baja de categorías. No se puede borrar una categoría que tiene productos.

### Clientes y pedidos (`pedidos/`)
- Clientes con nombre, apellido, DNI o CUIT (con dígito verificador), teléfono, correo, dirección y viajante asignado.
- El viajante ve y carga solo sus clientes y sus pedidos.
- Al cargar un pedido se ve el stock de cada producto, el subtotal y el total antes de confirmar. No deja pedir más de lo que hay.
- Un pedido se puede editar o cancelar mientras está Pendiente.
- Estados del pedido: `Pendiente → Preparado → Controlado → Facturado → Entregado` (y `Cancelado`). Cada cambio queda en el historial.
- Búsqueda por número de pedido o por cliente. Los pendientes se ordenan del más viejo al más nuevo y muestran sus productos.

### Stock (`pedidos/`)
- Inventario con aviso de stock bajo y de productos próximos a vencer (30 días o menos).
- Movimientos de stock (entrada, salida y ajuste) con motivo y usuario. El stock se descuenta solo cuando el pedido pasa a Preparado.
- Historial de movimientos con filtro por tipo y por rango de fechas.

### Usuarios y roles (`cuentas/`)
- Roles: **Viajante**, **Administración**, **Depósito** y **Gerencia**, más el administrador del sistema.
- Cada rol ve su propio menú y solo entra a sus pantallas. Los permisos están en `cuentas/permisos.py`.
- Registro con aprobación del administrador, y alta, edición y baja de usuarios.
- Bloqueo de ingreso después de varios intentos fallidos (django-axes).

| Rol | Qué puede hacer |
|---|---|
| Viajante | Consulta productos, carga sus clientes y sus pedidos y sigue su estado. |
| Administración | Productos, categorías, clientes, pedidos y facturación. |
| Depósito | Stock, movimientos, preparación, control y entrega de pedidos. |
| Gerencia | Consulta el panel, los pedidos y el stock, y administra los usuarios. |

## Tecnologías

| Componente | Tecnología |
|---|---|
| Backend | Django 5.2 / Python 3.12 |
| Base de datos | PostgreSQL (servidor) / SQLite (computadora local) |
| Servidor WSGI | Gunicorn |
| Archivos estáticos | WhiteNoise |
| Seguridad del ingreso | django-axes |
| Pruebas | Django TestCase, pytest-django, factory-boy |
| Contenedores | Docker y Docker Compose |

## Instalación

### En la computadora (sin Docker)

```bash
# Clonar el repositorio
git clone https://github.com/tasgrupopp2-source/Sabor-Andino.git
cd Sabor-Andino

# Crear y activar el entorno virtual
python -m venv venv
venv\Scripts\activate            # Windows (cmd o PowerShell)
# source venv/Scripts/activate  # Windows con Git Bash
# source venv/bin/activate      # Linux o Mac

# Instalar dependencias
pip install -r requirements.txt

# Usar SQLite (sin PostgreSQL).
# Elegí la línea según la terminal que uses:
# Windows (cmd):
set DJANGO_DB_ENGINE=django.db.backends.sqlite3
# Windows (PowerShell):
# $env:DJANGO_DB_ENGINE="django.db.backends.sqlite3"
# Git Bash, Linux o Mac:
# export DJANGO_DB_ENGINE=django.db.backends.sqlite3

# Crear la base de datos
python manage.py migrate

# Crear el administrador del sistema
python manage.py createsuperuser

# Cargar los datos de prueba
python manage.py seed_data

# Iniciar el servidor
python manage.py runserver
```

Después entrá a http://127.0.0.1:8000

### Con Docker

```bash
# Crear el .env con claves seguras
python scripts/configurar.py

# Levantar los servicios
docker compose up -d

# Crear el administrador y cargar los datos de prueba
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_data
```

## Pruebas automatizadas

Con el entorno virtual activado y la variable `DJANGO_DB_ENGINE` del paso anterior:

```bash
python manage.py test
```

Son 61 pruebas sobre productos, pedidos, stock, clientes, usuarios y permisos por rol. Todas tienen que terminar en `OK`.

## Usuarios de prueba

Los crea `python manage.py seed_data`:

| Usuario | Contraseña | Rol |
|---|---|---|
| *(el que creaste con createsuperuser)* | *(la que elegiste)* | Administrador del sistema |
| viajante1 / viajante2 / viajante3 | viajante1pass / viajante2pass / viajante3pass | Viajante |
| admin1 / admin2 | admin1pass / admin2pass | Administración |
| deposito1 / deposito2 | deposito1pass / deposito2pass | Depósito |
| gerencia1 | gerencia1pass | Gerencia |

`viajante4` está dado de baja, para mostrar que un usuario inactivo no puede ingresar.

Los datos de prueba incluyen 10 categorías, 19 productos (algunos bajo el mínimo y otros próximos a vencer), 12 clientes de Salta, 14 pedidos en todos los estados y 30 movimientos de stock.

## Estructura del proyecto

```
Sabor-Andino/
├── config/       # Configuración y URLs principales
├── catalogo/     # Productos y categorías
├── pedidos/      # Clientes, pedidos, historial de estados y stock
├── cuentas/      # Ingreso, registro, usuarios, roles y permisos
├── inicio/       # Pantalla de inicio y panel principal
├── dashboard/    # Redirige /dashboard/ al panel principal
├── templates/    # Pantallas HTML
├── static/       # Estilos, imágenes y JavaScript
├── scripts/      # Script para crear el .env
├── Dockerfile
├── compose.yaml
├── requirements.txt
└── manage.py
```

El módulo `suppliers/` (proveedores y órdenes de compra) quedó fuera del alcance del proyecto: no figura en el menú y no forma parte de las historias de usuario.

## Variables de entorno

Ver `.env.example`. Las claves (`DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`) **nunca** se suben al repositorio.

## Licencia

Proyecto académico — Práctica Profesional II, ISDEM N.º 8207, 2026.
