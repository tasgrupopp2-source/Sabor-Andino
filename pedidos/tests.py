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

    # ── Pruebas de las historias terminadas en el Sprint N.º 2 ──

    def _datos_pedido(self, lineas, cliente=None, total_inicial=0):
        datos = {
            "cliente": (cliente or self.cliente).pk,
            "observaciones": "",
            "detalles-TOTAL_FORMS": str(len(lineas)),
            "detalles-INITIAL_FORMS": str(total_inicial),
            "detalles-MIN_NUM_FORMS": "1",
            "detalles-MAX_NUM_FORMS": "1000",
        }
        for i, (producto, cantidad) in enumerate(lineas):
            datos[f"detalles-{i}-producto"] = producto.pk
            datos[f"detalles-{i}-cantidad"] = cantidad
        return datos

    def test_hu09_no_se_puede_pedir_mas_que_el_stock(self):
        self.client.force_login(self.viajante)
        antes = Pedido.objects.count()
        response = self.client.post(
            reverse("pedidos:crear"), self._datos_pedido([(self.p1, 50)])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Solo hay 10 unidades de Comino en stock")
        self.assertEqual(Pedido.objects.count(), antes)

    def test_hu08_pedido_con_varios_productos_y_total(self):
        self.client.force_login(self.viajante)
        response = self.client.post(
            reverse("pedidos:crear"),
            self._datos_pedido([(self.p1, 2), (self.p2, 3), (self.p3, 3)]),
        )
        pedido = Pedido.objects.latest("pk")
        self.assertRedirects(response, pedido.get_absolute_url())
        self.assertEqual(pedido.detalles.count(), 3)
        # (2 * 100) + (3 * 200) + (3 * 50) = 950
        self.assertEqual(pedido.total, Decimal("950.00"))

    def test_hu08_no_se_repite_un_producto_en_el_pedido(self):
        self.client.force_login(self.viajante)
        antes = Pedido.objects.count()
        response = self.client.post(
            reverse("pedidos:crear"), self._datos_pedido([(self.p1, 1), (self.p1, 2)])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "está cargado dos veces")
        self.assertEqual(Pedido.objects.count(), antes)
        # Y la base tampoco lo deja (clave compuesta pedido + producto).
        with self.assertRaises(IntegrityError), transaction.atomic():
            DetallePedido.objects.create(
                pedido=self.pedido, producto=self.p1, cantidad=1, precio_unitario=self.p1.precio
            )

    def test_hu10_busqueda_por_numero(self):
        otro = Pedido.objects.create(cliente=self.cliente, creado_por=self.viajante)
        self.client.force_login(self.deposito)
        response = self.client.get(reverse("pedidos:lista"), {"q": f"#{otro.pk}"})
        self.assertEqual(list(response.context["object_list"]), [otro])

    def test_hu12_pendientes_del_mas_viejo_al_mas_nuevo(self):
        nuevo = Pedido.objects.create(cliente=self.cliente, creado_por=self.viajante)
        self.client.force_login(self.deposito)
        response = self.client.get(reverse("pedidos:lista"), {"estado": "pendiente"})
        self.assertEqual(list(response.context["object_list"]), [self.pedido, nuevo])
        self.assertContains(response, "2 × Comino")

    def test_editar_y_cancelar_solo_pendientes(self):
        self.client.force_login(self.viajante)
        datos = self._datos_pedido([(self.p1, 3)], total_inicial=1)
        datos["detalles-0-id"] = self.detalle1.pk
        datos["detalles-0-pedido"] = self.pedido.pk
        self.client.post(reverse("pedidos:editar", args=[self.pedido.pk]), datos)
        self.detalle1.refresh_from_db()
        self.assertEqual(self.detalle1.cantidad, 3)

        self.client.post(reverse("pedidos:cancelar", args=[self.pedido.pk]))
        self.pedido.refresh_from_db()
        self.assertEqual(self.pedido.estado, Pedido.Estado.CANCELADO)
        self.assertTrue(
            HistorialEstadoPedido.objects.filter(pedido=self.pedido, estado_nuevo="cancelado").exists()
        )
        # Ya no está pendiente: no se puede editar.
        response = self.client.get(reverse("pedidos:editar", args=[self.pedido.pk]))
        self.assertEqual(response.status_code, 404)

    def test_hu07_telefono_obligatorio_y_viajante_asignado(self):
        self.client.force_login(self.viajante)
        datos = {"nombre": "Luis", "apellido": "Rojas", "documento": "30111222", "activo": "on"}
        response = self.client.post(reverse("pedidos:cliente_crear"), datos)
        self.assertEqual(response.status_code, 200)
        self.assertIn("telefono", response.context["form"].errors)
        datos["telefono"] = "387 4123456"
        self.client.post(reverse("pedidos:cliente_crear"), datos)
        cliente = Cliente.objects.get(documento="30111222")
        self.assertEqual(cliente.viajante, self.viajante)

    def test_hu07_administracion_tiene_que_elegir_viajante(self):
        admin = Usuario.objects.create_user(
            "admin", "admin@test.invalid", "Temporal-segura-298!",
            role=Usuario.Role.ADMINISTRACION, estado=Usuario.Estado.APROBADO, is_active=True,
        )
        self.client.force_login(admin)
        datos = {
            "nombre": "Marta", "apellido": "Cruz", "documento": "30222333",
            "telefono": "387 4555666", "activo": "on",
        }
        response = self.client.post(reverse("pedidos:cliente_crear"), datos)
        self.assertEqual(response.status_code, 200)
        self.assertIn("viajante", response.context["form"].errors)
        datos["viajante"] = self.viajante.pk
        self.client.post(reverse("pedidos:cliente_crear"), datos)
        self.assertEqual(Cliente.objects.get(documento="30222333").viajante, self.viajante)

    def test_hu01_viajante_no_ve_pedidos_ajenos_ni_stock(self):
        ajeno = Cliente.objects.create(
            nombre="Otro", apellido="Cliente", documento="27-33456120-3",
            viajante=self.otro_viajante,
        )
        pedido_ajeno = Pedido.objects.create(cliente=ajeno, creado_por=self.otro_viajante)
        self.client.force_login(self.viajante)
        lista = self.client.get(reverse("pedidos:lista")).context["object_list"]
        self.assertNotIn(pedido_ajeno, list(lista))
        self.assertEqual(
            self.client.get(reverse("pedidos:pedido_detalle", args=[pedido_ajeno.pk])).status_code, 404
        )
        self.assertEqual(self.client.get(reverse("stock:inventory")).status_code, 403)
        self.assertEqual(self.client.get(reverse("pedidos:movimientos")).status_code, 403)

    def test_hu06_proximo_a_vencer(self):
        from datetime import timedelta
        from django.utils import timezone
        self.p1.fecha_vencimiento = timezone.localdate() + timedelta(days=10)
        self.p1.save()
        self.p2.fecha_vencimiento = timezone.localdate() + timedelta(days=90)
        self.p2.save()
        self.assertEqual(self.p1.estado_vencimiento, "proximo")
        self.assertEqual(self.p2.estado_vencimiento, "")
        self.client.force_login(self.deposito)
        response = self.client.get(reverse("stock:inventory"), {"estado": "vence"})
        self.assertEqual(list(response.context["object_list"]), [self.p1])
        self.assertContains(response, "Próximo a vencer")

    def test_hu15_movimientos_por_rango_de_fechas(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import MovimientoStock
        viejo = MovimientoStock.objects.create(
            producto=self.p1, tipo="entrada", cantidad=5, motivo="Compra", registrado_por=self.deposito
        )
        MovimientoStock.objects.filter(pk=viejo.pk).update(fecha=timezone.now() - timedelta(days=20))
        nuevo = MovimientoStock.objects.create(
            producto=self.p2, tipo="entrada", cantidad=3, motivo="Compra", registrado_por=self.deposito
        )
        self.client.force_login(self.deposito)
        desde = (timezone.localdate() - timedelta(days=5)).isoformat()
        response = self.client.get(reverse("pedidos:movimientos"), {"desde": desde})
        self.assertEqual(list(response.context["object_list"]), [nuevo])
