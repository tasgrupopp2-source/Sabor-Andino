# Sabores Andinos — actualización integral de interfaces

Parche construido directamente sobre **Sabores-Andinos-Sistema(1).rar**. No es otro proyecto aparte.

## Qué módulos quedaron rediseñados
- Dashboard
- Productos
- Clientes
- Pedidos
- Stock
- Proveedores
- Órdenes de compra

## Qué NO se tocó
- Splash screen
- Login
- Modelos
- Base de datos
- Lógica central del negocio
- Roles y permisos existentes

## Qué se agregó visualmente
- Nuevo estilo unificado tipo panel moderno, siguiendo la línea de las imágenes de referencia.
- Tarjetas KPI.
- Gráficos visuales integrados en Dashboard, Productos, Clientes y Pedidos.
- Nuevas cabeceras, filtros y tablas para los listados principales.
- Menú lateral visualmente renovado.

## Instalar en Windows
1. Hacé una copia de seguridad de tu carpeta actual y de tu base de datos.
2. Extraé este ZIP.
3. Copiá las carpetas y archivos dentro de tu carpeta existente `Sabores-Andinos-Sistema` (donde está `manage.py`). Aceptá combinar carpetas y reemplazar los archivos coincidentes.
4. Conservá tu `.env`, `db.sqlite3`, entorno virtual y configuración actual. Este parche no te los reemplaza.
5. Ejecutá tu proyecto como lo hacés normalmente.

Si usás entorno local con SQLite:
- `python manage.py runserver --settings=config.settings_local`

## Archivos principalmente modificados
- `templates/inicio/home.html`
- `templates/dashboard/home.html`
- `templates/catalogo/lista.html`
- `templates/pedidos/cliente_lista.html`
- `templates/pedidos/pedido_lista.html`
- `templates/suppliers/supplier_list.html`
- `templates/suppliers/purchase_order_list.html`
- `templates/stock/inventory.html`
- `templates/andino/*`
- `static/andino/css/panel.css`
- `static/andino/js/panel.js`
- `inicio/views.py`
- `catalogo/views.py`
- `pedidos/views.py`
- `suppliers/views.py`

## Observaciones
- Los gráficos están construidos con HTML/CSS y datos reales del sistema, sin agregar dependencias nuevas.
- El estilo nuevo se aplicó sobre las pantallas principales de listado y tablero.
- Formularios y pantallas de detalle secundarias mantienen en gran parte su estructura existente.
- No se agregaron migraciones nuevas.
- El splash y el login quedaron intactos.

## Verificación realizada
- Se revisó la estructura del proyecto y se mantuvo la arquitectura Django existente.
- Se validó la sintaxis Python de las vistas modificadas.
- No se pudo ejecutar `manage.py check` en este entorno porque aquí no está disponible Django instalado, así que esa comprobación final la debés correr en tu entorno local/virtual donde ya tenés el proyecto funcionando.
