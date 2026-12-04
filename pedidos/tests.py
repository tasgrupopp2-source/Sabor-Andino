from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from catalogo.models import Categoria, Producto
from cuentas.models import Usuario
from .models import Cliente, DetallePedido, HistorialEstadoPedido, Pedido
from .services import CambioEstadoError, cambiar_estado_pedido
from .validators import validar_cambio_estado, validar_stock_disponible


class PedidosTests(TestCase):
    def setUp(self):
        self.deposito = Usuario.objects.create_user(
            "deposito", "deposito@test.invalid", "Temporal-segura-298!",
            role=Usuario.Role.DEPOSITO, estado=Usuario.Estado.APROBADO, is_active=True,
        )
        self.viajante = Usuario.objects.create_user(
            "viajante", "viajante@test.invalid", "Temporal-segura-298!",
            role=Usuario.Role.VIAJANTE, estado=Usuario.Estado.APROBADO, is_active=True,
        )
        self.otro_viajante = Usuario.objects.create_user(
            "otro_viajante", "otro@test.invalid", "Temporal-segura-298!",
            role=Usuario.Role.VIAJANTE, estado=Usuario.Estado.APROBADO, is_active=True,
        )
        self.categoria = Categoria.objects.create(nombre="Especias")
        self.p1 = Producto.objects.create(
            codigo="P-01", nombre="Comino", categoria=self.categoria,
            precio=Decimal("100.00"), stock=10, stock_minimo=2,
            creado_por=self.deposito, actualizado_por=self.deposito,
        )
        self.p2 = Producto.objects.create(
            codigo="P-02", nombre="Pimentón", categoria=self.categoria,
            precio=Decimal("200.00"), stock=15, stock_minimo=3,
            creado_por=self.deposito, actualizado_por=self.deposito,
        )
        self.p3 = Producto.objects.create(
            codigo="P-03", nombre="Orégano", categoria=self.categoria,
            precio=Decimal("50.00"), stock=20, stock_minimo=5,
            creado_por=self.deposito, actualizado_por=self.deposito,
        )
        self.cliente = Cliente.objects.create(
            nombre="Ana", apellido="Paz", documento="20-12345678-3",
            viajante=self.viajante
        )
        self.pedido = Pedido.objects.create(cliente=self.cliente, creado_por=self.viajante)
        self.detalle1 = DetallePedido.objects.create(
            pedido=self.pedido, producto=self.p1, cantidad=2,
            precio_unitario=self.p1.precio,
        )

    def test_crear_pedido_con_detalles(self):
        self.assertEqual(self.pedido.detalles.count(), 1)
        self.assertEqual(self.detalle1.subtotal, Decimal("200.00"))

    def test_calcular_total(self):
        # 3 items -> total correcto: (2 * 100) + (1 * 200) + (4 * 50) = 200 + 200 + 200 = 600
        DetallePedido.objects.create(
            pedido=self.pedido, producto=self.p2, cantidad=1,
            precio_unitario=self.p2.precio,
        )
        DetallePedido.objects.create(
            pedido=self.pedido, producto=self.p3, cantidad=4,
            precio_unitario=self.p3.precio,
        )
        self.assertEqual(self.pedido.detalles.count(), 3)
        self.assertEqual(self.pedido.calcular_total(), Decimal("600.00"))
        self.assertEqual(self.pedido.total, Decimal("600.00"))

    def test_cambio_estado_valido(self):
        valido, mensaje = validar_cambio_estado(
            self.pedido, Pedido.Estado.PREPARADO, self.deposito
        )
        self.assertTrue(valido, mensaje)

    def test_cambio_estado_invalido_rol(self):
        valido, mensaje = validar_cambio_estado(
            self.pedido, Pedido.Estado.PREPARADO, self.viajante
        )
        self.assertFalse(valido)
        self.assertIn("permiso", mensaje)

    def test_cambio_estado_invalido_salto(self):
        valido, mensaje = validar_cambio_estado(
            self.pedido, Pedido.Estado.CONTROLADO, self.deposito
        )
        self.assertFalse(valido)
        self.assertIn("siguiente", mensaje)

    def test_stock_descuenta_al_preparar(self):
        cambiar_estado_pedido(self.pedido, Pedido.Estado.PREPARADO, self.deposito)
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 8)
        self.assertEqual(HistorialEstadoPedido.objects.count(), 1)

    def test_stock_insuficiente(self):
        self.p1.stock = 1
        self.p1.save(update_fields=["stock"])
        self.assertEqual(validar_stock_disponible(self.pedido), [self.p1])
        with self.assertRaises(CambioEstadoError):
            cambiar_estado_pedido(self.pedido, Pedido.Estado.PREPARADO, self.deposito)
        self.p1.refresh_from_db()
        self.pedido.refresh_from_db()
        self.assertEqual(self.p1.stock, 1)
        self.assertEqual(self.pedido.estado, Pedido.Estado.PENDIENTE)

    def test_crear_cliente(self):
        cliente = Cliente.objects.create(
            nombre="Carlos", apellido="Gómez", documento="20-87654321-4",
            telefono="11223344", direccion="Calle 123", viajante=self.viajante
        )
        self.assertEqual(cliente.nombre, "Carlos")
        self.assertEqual(cliente.documento, "20-87654321-4")
        self.assertEqual(cliente.viajante, self.viajante)

    def test_cuit_duplicado(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Cliente.objects.create(
                nombre="Otro", apellido="Paz", documento="20-12345678-3"
            )

    def test_viajante_ve_solo_sus_clientes(self):
        Cliente.objects.create(
            nombre="Cliente", apellido="Ajeno", documento="20-99999999-9",
            viajante=self.otro_viajante
        )
        self.client.force_login(self.viajante)
        response = self.client.get(reverse("pedidos:clientes"))
        self.assertEqual(response.status_code, 200)
        object_list = list(response.context["object_list"])
        self.assertIn(self.cliente, object_list)
        for c in object_list:
            self.assertEqual(c.viajante, self.viajante)
