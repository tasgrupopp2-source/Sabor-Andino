
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from cuentas.models import Usuario
from .models import Categoria, Producto


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        }
    },
)
class CatalogoTests(TestCase):
    # Prepara los usuarios, la categoría y el producto de prueba.
    def setUp(self):
        self.admin = Usuario.objects.create_superuser(
            "admin", "admin@example.test", "Temporal-segura-298!"
        )
        self.operador = Usuario.objects.create_user(
            "operador", "operador@example.test", "Temporal-segura-298!",
            estado="aprobado", is_active=True,
        )
        # Depósito no puede dar de baja productos ni manejar categorías.
        self.deposito = Usuario.objects.create_user(
            "deposito", "deposito@example.test", "Temporal-segura-298!",
            estado="aprobado", is_active=True, role="deposito",
        )
        self.categoria = Categoria.objects.create(nombre="Librería")
        self.producto = Producto.objects.create(
            codigo="P-01", nombre="Cuaderno", categoria=self.categoria,
            precio="100.00", stock=2,
            creado_por=self.admin, actualizado_por=self.admin,
        )
        self.data = {
            "codigo": "p-02", "nombre": "Otro", "categoria": self.categoria.pk,
            "descripcion": "Texto", "precio": "20.50", "stock": 5, "activo": "on",
        }

    # Verifica que los usuarios anónimos no puedan consultar ni modificar productos.
    def test_anonimo_no_lee_ni_escribe(self):
        for name, args in [
            ("lista", []), ("detalle", [self.producto.pk]), ("crear", []),
            ("editar", [self.producto.pk]), ("eliminar", [self.producto.pk]),
            ("categorias", []),
        ]:
            self.assertEqual(
                self.client.get(reverse("catalogo:" + name, args=args)).status_code, 302
            )
        self.assertEqual(self.client.post(reverse("catalogo:crear"), self.data).status_code, 302)
        self.assertEqual(Producto.objects.count(), 1)

    # Comprueba la creación, edición y eliminación según los permisos del usuario.
    def test_ciclo_completo_y_autoria(self):
        self.client.force_login(self.operador)
        self.data["creado_por"] = self.admin.pk
        self.client.post(reverse("catalogo:crear"), self.data)
        producto = Producto.objects.get(codigo="P-02")
        self.assertEqual(producto.creado_por, self.operador)
        self.assertContains(self.client.get(producto.get_absolute_url()), "Otro")

        self.data["nombre"] = "Actualizado"
        self.client.post(reverse("catalogo:editar", args=[producto.pk]), self.data)
        producto.refresh_from_db()
        self.assertEqual(producto.nombre, "Actualizado")

        # Depósito no puede dar de baja.
        self.client.force_login(self.deposito)
        self.assertEqual(
            self.client.post(reverse("catalogo:eliminar", args=[producto.pk])).status_code,
            403,
        )
        producto.refresh_from_db()
        self.assertTrue(producto.activo)

        # Administración sí: la baja es lógica (HU-04), el producto no se borra.
        self.client.force_login(self.operador)
        self.assertEqual(
            self.client.get(reverse("catalogo:eliminar", args=[producto.pk])).status_code,
            200,
        )
        self.client.post(reverse("catalogo:eliminar", args=[producto.pk]))
        producto.refresh_from_db()
        self.assertFalse(producto.activo)
        self.assertTrue(Producto.objects.filter(pk=producto.pk).exists())

    # HU-02: el catálogo muestra solo los activos, salvo que se filtren los inactivos.
    def test_catalogo_muestra_solo_activos(self):
        Producto.objects.create(
            codigo="P-09", nombre="Discontinuado", categoria=self.categoria,
            precio="10.00", stock=0, activo=False,
            creado_por=self.admin, actualizado_por=self.admin,
        )
        self.client.force_login(self.operador)
        response = self.client.get(reverse("catalogo:lista"))
        self.assertContains(response, "Cuaderno")
        self.assertNotContains(response, "Discontinuado")
        response = self.client.get(reverse("catalogo:lista"), {"estado": "inactivo"})
        self.assertContains(response, "Discontinuado")
        self.assertNotContains(response, "Cuaderno")

    # Verifica las validaciones de precio, stock y categoría.
    def test_precio_stock_y_categoria_invalidos(self):
        self.client.force_login(self.operador)
        for field, value in [
            ("precio", "-1"), ("stock", "-1"), ("categoria", 999999)
        ]:
            data = {**self.data, field: value}
            response = self.client.post(reverse("catalogo:crear"), data)
            self.assertEqual(response.status_code, 200)
            self.assertIn(field, response.context["form"].errors)
        self.assertEqual(Producto.objects.count(), 1)

    # Comprueba que no se permitan códigos duplicados.
    def test_codigo_duplicado_y_espacios(self):
        self.client.force_login(self.operador)
        self.data["codigo"] = " p-01 "
        response = self.client.post(reverse("catalogo:crear"), self.data)
        self.assertIn("codigo", response.context["form"].errors)

    # Comprueba la restricción de precio directamente en la base de datos.
    def test_restriccion_precio_en_base(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Producto.objects.filter(pk=self.producto.pk).update(precio=-1)

    # Impide eliminar categorías que tienen productos asociados.
    def test_categoria_con_productos_no_se_borra(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("catalogo:categoria_eliminar", args=[self.categoria.pk])
        )
        self.assertContains(response, "No se puede eliminar una categoría con productos")
        self.assertTrue(Categoria.objects.filter(pk=self.categoria.pk).exists())

    # Comprueba el CRUD de categorías y sus permisos.
    def test_crud_categorias_y_permisos(self):
        self.client.force_login(self.deposito)
        self.assertEqual(
            self.client.post(
                reverse("catalogo:categoria_crear"), {"nombre": "Nueva"}
            ).status_code,
            403,
        )

        # Administración maneja las categorías.
        self.client.force_login(self.operador)
        self.client.post(reverse("catalogo:categoria_crear"), {"nombre": "Nueva"})
        c = Categoria.objects.get(nombre="Nueva")
        self.client.post(
            reverse("catalogo:categoria_editar", args=[c.pk]),
            {"nombre": "Actualizada"},
        )
        c.refresh_from_db()
        self.assertEqual(c.nombre, "Actualizada")
        self.client.post(reverse("catalogo:categoria_eliminar", args=[c.pk]))
        self.assertFalse(Categoria.objects.filter(pk=c.pk).exists())

    # Comprueba la búsqueda, paginación y escape de contenido HTML.
    def test_busqueda_paginacion_y_escape_html(self):
        self.client.force_login(self.operador)
        self.producto.nombre = '<script>alert("x")</script>'
        self.producto.save()
        response = self.client.get(self.producto.get_absolute_url())
        self.assertNotContains(response, '<script>alert("x")</script>')
        self.assertContains(response, "&lt;script&gt;")

        self.assertEqual(
            self.client.get(reverse("catalogo:lista"), {"q": "P-01"})
            .context["paginator"].count,
            1,
        )
        self.assertContains(
            self.client.get(reverse("catalogo:lista"), {"q": "inexistente"}),
            "No encontramos coincidencias",
        )

        for n in range(13):
            Producto.objects.create(
                codigo=f"OTRO-{n}", nombre=f"Producto {n}",
                categoria=self.categoria, precio=1, stock=0,
                creado_por=self.admin, actualizado_por=self.admin,
            )

        self.assertEqual(
            len(self.client.get(reverse("catalogo:lista")).context["object_list"]), 12
        )
        self.assertEqual(
            len(
                self.client.get(reverse("catalogo:lista"), {"page": 2})
                .context["object_list"]
            ),
            2,
        )

    # Verifica que CSRF bloquee las modificaciones sin token válido.
    def test_csrf_impide_modificacion(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.operador)
        self.assertEqual(client.post(reverse("catalogo:crear"), self.data).status_code, 403)

    # Comprueba que la carga de datos demo no sobrescriba modificaciones existentes.
    def test_demo_repetible_sin_sobrescribir(self):
        call_command("cargar_demo", usuario="admin", verbosity=0)
        p = Producto.objects.get(codigo="DEMO-001")
        p.stock = 999
        p.save()
        cantidad = Producto.objects.count()

        call_command("cargar_demo", usuario="admin", verbosity=0)
        p.refresh_from_db()
        self.assertEqual(p.stock, 999)
        self.assertEqual(Producto.objects.count(), cantidad)

    # Comprueba el endpoint de salud y la respuesta para productos inexistentes.
    def test_salud_y_pagina_inexistente(self):
        self.assertEqual(
            self.client.get(reverse("inicio:salud")).json(), {"estado": "ok"}
        )
        self.client.force_login(self.operador)
        self.assertEqual(
            self.client.get(reverse("catalogo:detalle", args=[999999])).status_code,
            404,
        )
