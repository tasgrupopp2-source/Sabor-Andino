"""Carga datos de prueba realistas para Sabor Andino S.R.L.

Crea al menos 10 registros por tabla: usuarios de cada rol, categorías,
productos (algunos bajo el mínimo y otros próximos a vencer), clientes de
Salta con DNI o CUIT válidos, pedidos en todos los estados, su historial y
los movimientos de stock. Se puede ejecutar varias veces sin duplicar datos.
"""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalogo.models import Categoria, Producto
from pedidos.models import (
    Cliente,
    DetallePedido,
    HistorialEstadoPedido,
    MovimientoStock,
    Pedido,
)
from pedidos.services import cambiar_estado_pedido

# usuario, nombre, apellido, rol, activo
USUARIOS = [
    ("viajante1", "Carlos", "Mamaní", "viajante", True),
    ("viajante2", "Lucía", "Cruz", "viajante", True),
    ("viajante3", "Diego", "Tolaba", "viajante", True),
    ("admin1", "Marcela", "Ríos", "administracion", True),
    ("admin2", "Javier", "Quispe", "administracion", True),
    ("deposito1", "Ramón", "Choque", "deposito", True),
    ("deposito2", "Silvia", "Vargas", "deposito", True),
    ("gerencia1", "Roberto", "Zerpa", "gerencia", True),
    ("viajante4", "Hugo", "Cardozo", "viajante", False),
]

CATEGORIAS = [
    ("Especias y Condimentos", "Especias molidas y en grano."),
    ("Hierbas Aromáticas", "Hierbas secas de la Quebrada y los Valles."),
    ("Ajíes y Pimentones", "Ajíes, pimentones y mezclas picantes."),
    ("Frutos Secos", "Nueces, almendras y maní."),
    ("Cereales y Legumbres", "Quinoa, amaranto y legumbres."),
    ("Harinas y Premezclas", "Harinas de maíz, quinoa y algarroba."),
    ("Infusiones y Yerbas", "Yerbas compuestas y hierbas para infusión."),
    ("Semillas", "Semillas de chía, lino y girasol."),
    ("Sales", "Sales de las Salinas Grandes y saborizadas."),
    ("Aceites y Vinagres", "Aceites de oliva y vinagres de la región."),
]

# código, nombre, categoría, precio, stock inicial, stock mínimo, vence en (días)
PRODUCTOS = [
    ("AND-001", "Comino molido 250 g", 0, 3200, 120, 20, 300),
    ("AND-002", "Orégano de la Quebrada 100 g", 1, 2100, 90, 15, 20),
    ("AND-003", "Pimentón dulce 250 g", 2, 2800, 110, 20, 400),
    ("AND-004", "Ají molido picante 250 g", 2, 2600, 8, 15, 250),
    ("AND-005", "Nueces de Cafayate 500 g", 3, 9800, 40, 10, 12),
    ("AND-006", "Quinoa real 1 kg", 4, 7400, 60, 12, 360),
    ("AND-007", "Harina de maíz amarillo 1 kg", 5, 1900, 80, 20, 150),
    ("AND-008", "Yerba con peperina 500 g", 6, 4300, 70, 15, 200),
    ("AND-009", "Chía 500 g", 7, 3600, 50, 10, 280),
    ("AND-010", "Sal de las Salinas Grandes 1 kg", 8, 1500, 150, 30, None),
    ("AND-011", "Aceite de oliva de Cafayate 500 ml", 9, 8900, 35, 8, 365),
    ("AND-012", "Peperina seca 50 g", 1, 1800, 6, 10, 25),
    ("AND-013", "Coriandro en grano 100 g", 0, 1700, 65, 10, 330),
    ("AND-014", "Amaranto 500 g", 4, 3900, 45, 10, -5),
    ("AND-015", "Almendras peladas 500 g", 3, 11200, 30, 8, 180),
    ("AND-016", "Harina de algarroba 500 g", 5, 4100, 4, 10, 120),
    ("AND-017", "Muña muña 50 g", 6, 1600, 55, 10, 210),
    ("AND-018", "Semillas de lino 500 g", 7, 2300, 60, 10, 240),
]

# nombre, apellido, documento, teléfono, dirección, viajante
CLIENTES = [
    ("María Fernanda", "Gutiérrez", "20-25874412-9", "387 431-2210", "Av. Belgrano 1250, Salta", "viajante1"),
    ("Pedro Nicolás", "Quiroga", "30-71234567-1", "387 422-8745", "Caseros 845, Salta", "viajante1"),
    ("Rosa", "Yapura", "27-33456120-3", "387 154-118920", "Av. San Martín 2310, Salta", "viajante1"),
    ("Silvina", "Lamas", "30-70983451-3", "387 439-6650", "Alvarado 1120, Salta", "viajante1"),
    ("Jorge Luis", "Ibáñez", "20-29874563-2", "3876 52-4471", "Güemes 410, San Lorenzo", "viajante2"),
    ("Gustavo", "Mendoza", "30-70415823-4", "387 421-5827", "Caseros 444, Salta", "viajante2"),
    ("Ana Belén", "Saravia", "27-28741596-1", "387 155-902341", "Balcarce 980, Salta", "viajante2"),
    ("Pablo Andrés", "Rivero", "23-31254789-9", "3868 42-1150", "Av. Güemes 120, Cafayate", "viajante2"),
    ("Natalia", "Cortés", "34125698", "387 156-334512", "España 1550, Salta", "viajante3"),
    ("Esteban", "Figueroa", "29874412", "3887 49-3310", "Belgrano 320, Tilcara", "viajante3"),
    ("Mercedes", "Aramayo", "31456987", "387 154-772109", "Av. Chile 1650, Salta", "viajante3"),
    ("Héctor", "Burgos", "26874123", "3878 42-2245", "San Martín 75, Orán", "viajante3"),
]

# cliente, viajante, estado final, días atrás, [(producto, cantidad)], observación
PEDIDOS = [
    (0, "viajante1", "entregado", 26, [(0, 10), (2, 8)], "Entregar por la mañana."),
    (1, "viajante1", "entregado", 24, [(5, 6), (9, 20), (10, 3)], ""),
    (4, "viajante2", "entregado", 21, [(1, 12), (12, 6)], "Pago contra entrega."),
    (5, "viajante2", "facturado", 18, [(4, 4), (14, 3)], "Factura A."),
    (8, "viajante3", "facturado", 15, [(6, 15), (7, 10)], ""),
    (2, "viajante1", "controlado", 12, [(0, 5), (8, 6)], ""),
    (9, "viajante3", "controlado", 10, [(9, 25), (16, 8)], "Retira el cliente."),
    (6, "viajante2", "preparado", 8, [(13, 4), (17, 10)], ""),
    (3, "viajante1", "preparado", 6, [(7, 12), (5, 4)], "Dejar en el mostrador del local."),
    (10, "viajante3", "pendiente", 5, [(2, 6), (12, 4)], ""),
    (7, "viajante2", "pendiente", 4, [(10, 2), (14, 2)], "Envío a Cafayate."),
    (11, "viajante3", "pendiente", 3, [(6, 20), (9, 15)], ""),
    (0, "viajante1", "pendiente", 1, [(16, 6), (1, 5), (0, 4)], "Segundo pedido del mes."),
    (4, "viajante2", "cancelado", 9, [(4, 2)], "El cliente canceló por teléfono."),
]

# Recorrido de estados y rol que hace cada paso.
PASOS = [
    ("preparado", "deposito1"),
    ("controlado", "deposito2"),
    ("facturado", "admin1"),
    ("entregado", "deposito1"),
]

# producto, cantidad, motivo, días atrás
ENTRADAS = [
    (0, 40, "Compra a Distribuidora del Norte, remito 0003-00012451", 28),
    (2, 30, "Compra a Distribuidora del Norte, remito 0003-00012451", 28),
    (5, 20, "Compra a Cooperativa Quinoa Real, remito 0001-00004120", 27),
    (9, 50, "Compra a Salinas Grandes S.A., remito 0002-00008813", 25),
    (7, 25, "Compra a Yerbatera del NOA, remito 0005-00001987", 22),
    (1, 30, "Compra a Hierbas de la Quebrada, remito 0001-00000874", 20),
    (10, 12, "Compra a Olivares de Cafayate, remito 0004-00002251", 16),
    (6, 30, "Compra a Molino El Carril, remito 0002-00003374", 14),
    (12, 20, "Compra a Distribuidora del Norte, remito 0003-00012690", 11),
    (17, 20, "Compra a Semillas Salteñas, remito 0001-00001546", 7),
]


class Command(BaseCommand):
    help = "Carga datos de prueba de Sabor Andino (10 o más registros por tabla)."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        admin = User.objects.filter(is_superuser=True, is_active=True).first()
        if not admin:
            self.stdout.write(self.style.WARNING("Creá primero un superusuario activo."))
            return

        self.limpiar_datos_viejos()
        usuarios = self.crear_usuarios(User)

        if Cliente.objects.filter(documento=CLIENTES[0][2]).exists():
            self.stdout.write(self.style.SUCCESS("Los datos de prueba ya estaban cargados."))
            return

        categorias = [
            Categoria.objects.update_or_create(nombre=nombre, defaults={"descripcion": desc})[0]
            for nombre, desc in CATEGORIAS
        ]
        hoy = timezone.localdate()
        productos = []
        for codigo, nombre, cat, precio, stock, minimo, vence in PRODUCTOS:
            producto, _ = Producto.objects.update_or_create(
                codigo=codigo,
                defaults={
                    "nombre": nombre,
                    "categoria": categorias[cat],
                    "precio": Decimal(precio),
                    "stock": stock,
                    "stock_minimo": minimo,
                    "activo": True,
                    "fecha_vencimiento": hoy + timedelta(days=vence) if vence is not None else None,
                    "creado_por": usuarios["admin1"],
                    "actualizado_por": usuarios["admin1"],
                },
            )
            productos.append(producto)

        # Un producto dado de baja, para ver el filtro de inactivos (HU-02 y HU-04).
        Producto.objects.update_or_create(
            codigo="AND-099",
            defaults={
                "nombre": "Pimienta rosa 50 g (discontinuada)",
                "categoria": categorias[0],
                "precio": Decimal(2500),
                "stock": 0,
                "stock_minimo": 0,
                "activo": False,
                "creado_por": usuarios["admin1"],
                "actualizado_por": usuarios["admin2"],
            },
        )

        clientes = []
        for nombre, apellido, documento, telefono, direccion, viajante in CLIENTES:
            cliente, _ = Cliente.objects.update_or_create(
                documento=documento,
                defaults={
                    "nombre": nombre,
                    "apellido": apellido,
                    "telefono": telefono,
                    "email": f"{apellido.split()[0].lower()}.{nombre.split()[0].lower()}@correo.com.ar"
                    .replace("á", "a").replace("é", "e").replace("í", "i")
                    .replace("ó", "o").replace("ú", "u").replace("ñ", "n"),
                    "direccion": direccion,
                    "viajante": usuarios[viajante],
                    "activo": True,
                },
            )
            clientes.append(cliente)

        ahora = timezone.now()

        # Ingresos de mercadería.
        for prod, cantidad, motivo, dias in ENTRADAS:
            producto = productos[prod]
            Producto.objects.filter(pk=producto.pk).update(stock=producto.stock + cantidad)
            producto.refresh_from_db()
            mov = MovimientoStock.objects.create(
                producto=producto,
                tipo=MovimientoStock.Tipo.ENTRADA,
                cantidad=cantidad,
                motivo=motivo,
                registrado_por=usuarios["deposito1"],
            )
            MovimientoStock.objects.filter(pk=mov.pk).update(fecha=ahora - timedelta(days=dias, hours=3))

        # Pedidos: se crean pendientes y avanzan con el mismo servicio que usa el sistema,
        # así se descuenta el stock y queda el historial de estados.
        for cli, viajante, estado, dias, lineas, obs in PEDIDOS:
            pedido = Pedido.objects.create(
                cliente=clientes[cli], creado_por=usuarios[viajante], observaciones=obs
            )
            for prod, cantidad in lineas:
                DetallePedido.objects.create(
                    pedido=pedido,
                    producto=productos[prod],
                    cantidad=cantidad,
                    precio_unitario=productos[prod].precio,
                )
            fecha = ahora - timedelta(days=dias, hours=5)
            Pedido.objects.filter(pk=pedido.pk).update(creado=fecha)

            if estado == "cancelado":
                pedido._usuario_cambio = usuarios[viajante]
                pedido.estado = Pedido.Estado.CANCELADO
                pedido.save(update_fields=["estado", "actualizado"])
            else:
                cantidad_pasos = [p for p, _ in PASOS].index(estado) + 1 if estado != "pendiente" else 0
                for paso, (nuevo, usuario) in enumerate(PASOS[:cantidad_pasos], 1):
                    cambiar_estado_pedido(pedido, nuevo, usuarios[usuario])
                    momento = fecha + timedelta(hours=6 * paso)
                    HistorialEstadoPedido.objects.filter(
                        pedido=pedido, estado_nuevo=nuevo
                    ).update(fecha=momento)
                    MovimientoStock.objects.filter(pedido=pedido, fecha__gte=ahora - timedelta(minutes=5)).update(
                        fecha=momento
                    )
            HistorialEstadoPedido.objects.filter(pedido=pedido, fecha__gte=ahora - timedelta(minutes=5)).update(
                fecha=fecha + timedelta(hours=2)
            )

        # Un ajuste por inventario físico.
        producto = productos[15]
        mov = MovimientoStock.objects.create(
            producto=producto,
            tipo=MovimientoStock.Tipo.AJUSTE,
            cantidad=producto.stock,
            motivo="Ajuste por recuento de inventario físico",
            registrado_por=usuarios["deposito2"],
        )
        MovimientoStock.objects.filter(pk=mov.pk).update(fecha=ahora - timedelta(days=2))

        self.stdout.write(self.style.SUCCESS(
            f"Datos cargados: {User.objects.count()} usuarios, {Categoria.objects.count()} categorías, "
            f"{Producto.objects.count()} productos, {Cliente.objects.count()} clientes, "
            f"{Pedido.objects.count()} pedidos, {HistorialEstadoPedido.objects.count()} cambios de estado y "
            f"{MovimientoStock.objects.count()} movimientos de stock."
        ))

    def crear_usuarios(self, User):
        usuarios = {}
        for username, nombre, apellido, rol, activo in USUARIOS:
            user, creado = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@saborandino.com.ar",
                    "role": rol,
                    "estado": User.Estado.APROBADO,
                    "is_active": activo,
                },
            )
            user.first_name, user.last_name = nombre, apellido
            if creado:
                user.set_password(f"{username}pass")
            user.save()
            usuarios[username] = user
        return usuarios

    def limpiar_datos_viejos(self):
        """Borra los datos de ejemplo de la versión anterior ("Cliente Norte Demo")."""
        viejos = Cliente.objects.filter(apellido="Demo")
        if viejos.exists():
            pedidos = Pedido.objects.filter(cliente__in=viejos)
            MovimientoStock.objects.filter(pedido__in=pedidos).delete()
            pedidos.delete()
            viejos.delete()
        MovimientoStock.objects.filter(motivo__startswith="Movimiento demo").delete()
