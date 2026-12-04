
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Usuario
from .models import Categoria, Producto
from .validators import validar_precio_positivo, validar_stock_minimo


class ProductoBusinessTests(TestCase):
    # Prepara el usuario administrador y la categoría de prueba.
    def setUp(self):
        self.user = Usuario.objects.create_superuser(
            "admin", "admin@test.invalid", "Temporal-segura-298!"
        )
        self.categoria = Categoria.objects.create(nombre="Especias")

    # Verifica la creación y los valores iniciales del producto.
    def test_crear_producto(self):
        producto = Producto.objects.create(
            codigo="P-01", nombre="Comino", categoria=self.categoria,
            precio=Decimal("100.00"), stock=4, stock_minimo=2,
            creado_por=self.user, actualizado_por=self.user,
        )
        self.assertEqual(producto.nombre, "Comino")
        self.assertEqual(producto.precio, Decimal("100.00"))
        self.assertEqual(producto.stock, 4)
        self.assertEqual(producto.stock_minimo, 2)
        self.assertTrue(producto.activo)

    # Comprueba los distintos estados del inventario.
    def test_estado_stock_ok(self):
        producto = Producto(
            codigo="P-OK", nombre="Producto OK", categoria=self.categoria,
            precio=Decimal("10.00"), stock=10, stock_minimo=5,
        )
        self.assertEqual(producto.estado_stock, "ok")

    def test_estado_stock_low(self):
        producto = Producto(
            codigo="P-LOW", nombre="Producto Low", categoria=self.categoria,
            precio=Decimal("10.00"), stock=5, stock_minimo=5,
        )
        self.assertEqual(producto.estado_stock, "low")

    def test_estado_stock_out(self):
        producto = Producto(
            codigo="P-OUT", nombre="Producto Out", categoria=self.categoria,
            precio=Decimal("10.00"), stock=0, stock_minimo=5,
        )
        self.assertEqual(producto.estado_stock, "out")

    # Verifica las validaciones de precio y stock mínimo.
    def test_validaciones_de_precio_y_stock_minimo(self):
        with self.assertRaises(ValidationError):
            validar_precio_positivo(0)

        validar_stock_minimo(0)

        with self.assertRaises(ValidationError):
            validar_stock_minimo(-1)

    # Comprueba que el listado de productos responda correctamente.
    def test_producto_list_view(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("catalogo:lista"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "catalogo/lista.html")

    # Verifica que un usuario sin permisos reciba un error 403.
    def test_producto_create_sin_permiso(self):
        viajante = Usuario.objects.create_user(
            "viajante", "viajante@test.invalid", "Temporal-segura-298!",
            role=Usuario.Role.VIAJANTE, estado=Usuario.Estado.APROBADO,
            is_active=True,
        )
        self.client.force_login(viajante)
        response = self.client.get(reverse("catalogo:crear"))
        self.assertEqual(response.status_code, 403)
