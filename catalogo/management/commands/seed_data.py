from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from catalogo.models import Categoria, Producto
from pedidos.models import Cliente, DetallePedido, MovimientoStock, Pedido
from suppliers.models import PurchaseOrder, PurchaseOrderDetail, Supplier


class Command(BaseCommand):
    help = "Carga datos demo idempotentes para Sabores Andinos."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        admin = User.objects.filter(is_superuser=True, is_active=True).first()
        if not admin:
            self.stdout.write(self.style.WARNING("Creá primero un superusuario activo."))
            return

        roles = {
            "viajante1": User.Role.VIAJANTE,
            "admin1": User.Role.ADMINISTRACION,
            "deposito1": User.Role.DEPOSITO,
            "gerencia1": User.Role.GERENCIA,
        }
        users = {}
        for username, role in roles.items():
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": f"{username}@sabores-andinos.test",
                    "role": role,
                    "estado": User.Estado.APROBADO,
                    "is_active": True,
                },
            )
            if created:
                user.set_password(f"{username}pass")
                user.save(update_fields=["password"])
            users[role] = user

        category_names = [
            "Especias y Condimentos", "Hierbas Aromáticas", "Frutos Secos",
            "Cereales y Legumbres", "Aceites y Vinagres",
        ]
        categories = {
            name: Categoria.objects.get_or_create(nombre=name)[0]
            for name in category_names
        }
        product_names = [
            ("Pimentón Ahumado", category_names[0]), ("Comino Molido", category_names[0]),
            ("Orégano de Quebrada", category_names[0]), ("Sal de Maras", category_names[0]),
            ("Ají Molido", category_names[0]), ("Romero Fresco", category_names[1]),
            ("Tomillo Seco", category_names[1]), ("Menta Andina", category_names[1]),
            ("Albahaca Serrana", category_names[1]), ("Peperina", category_names[1]),
            ("Nueces de Nogal", category_names[2]), ("Maní Tostado", category_names[2]),
            ("Almendras", category_names[2]), ("Quinoa Real", category_names[3]),
            ("Porotos Negros", category_names[3]),
        ]
        product_objects = []
        for index, (name, category) in enumerate(product_names, 1):
            product, _ = Producto.objects.get_or_create(
                codigo=f"AND-{index:03d}",
                defaults={
                    "nombre": name,
                    "categoria": categories[category],
                    "precio": Decimal(1000 + index * 250),
                    "stock": 20 + index,
                    "stock_minimo": 5,
                    "creado_por": admin,
                    "actualizado_por": admin,
                },
            )
            product_objects.append(product)

        zones = ["Norte", "Sur", "Centro", "Este", "Oeste"]
        clients = []
        for index, zone in enumerate(zones, 1):
            client, _ = Cliente.objects.get_or_create(
                documento=f"20-{index:08d}-{index}",
                defaults={
                    "nombre": f"Cliente {zone}",
                    "apellido": "Demo",
                    "direccion": zone,
                    "viajante": users.get(User.Role.VIAJANTE),
                },
            )
            clients.append(client)

        demo_states = [
            Pedido.Estado.PENDIENTE,
            Pedido.Estado.PREPARADO,
            Pedido.Estado.CONTROLADO,
            Pedido.Estado.FACTURADO,
            Pedido.Estado.ENTREGADO,
        ]
        for index, client in enumerate(clients, 1):
            pedido, created = Pedido.objects.get_or_create(
                cliente=client,
                observaciones=f"Pedido demo {index}",
                defaults={
                    "creado_por": users[User.Role.VIAJANTE],
                    "estado": demo_states[index - 1],
                },
            )
            if created:
                for product in product_objects[index - 1:index + 1]:
                    cantidad = 1 + index
                    DetallePedido.objects.create(
                        pedido=pedido,
                        producto=product,
                        cantidad=cantidad,
                        precio_unitario=product.precio,
                    )
                    if pedido.estado != Pedido.Estado.PENDIENTE:
                        product.stock = max(0, product.stock - cantidad)
                        product.save(update_fields=["stock"])

        supplier_names = [
            "Distribuidora del Norte", "Importadora Andina", "Cooperativa Serrana"
        ]
        suppliers = []
        for index, name in enumerate(supplier_names, 1):
            supplier, _ = Supplier.objects.get_or_create(
                cuit=f"30-{index:08d}-{index}",
                defaults={"nombre": name, "creado_por": admin},
            )
            suppliers.append(supplier)

        for index, supplier in enumerate(suppliers, 1):
            order, created = PurchaseOrder.objects.get_or_create(
                supplier=supplier,
                observaciones=f"Orden demo {index}",
                defaults={"creado_por": users[User.Role.ADMINISTRACION]},
            )
            if created:
                PurchaseOrderDetail.objects.create(
                    order=order,
                    producto=product_objects[index - 1],
                    cantidad=5,
                    precio_unitario=product_objects[index - 1].precio,
                )

        for index, product in enumerate(product_objects[:10], 1):
            MovimientoStock.objects.get_or_create(
                producto=product,
                tipo=MovimientoStock.Tipo.ENTRADA if index % 2 else MovimientoStock.Tipo.SALIDA,
                cantidad=index,
                motivo=f"Movimiento demo {index}",
                defaults={"registrado_por": users[User.Role.DEPOSITO]},
            )

        self.stdout.write(self.style.SUCCESS("Datos demo cargados de forma idempotente."))
