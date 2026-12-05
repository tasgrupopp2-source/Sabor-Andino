"""Permisos por rol: qué pantallas puede usar cada perfil.

El superusuario (administrador del sistema) puede entrar a todo.
Las pantallas que no figuran acá (ingreso, registro, salida, splash)
quedan abiertas como antes.
"""

V = "viajante"
A = "administracion"
D = "deposito"
G = "gerencia"
TODOS = (V, A, D, G)
SOLO_SUPERUSUARIO = ()

PERMISOS = {
    # Panel principal (resumen de pedidos y stock)
    "inicio:home": (A, G),
    "inicio:dashboard": (A, G),
    # Productos
    "catalogo:lista": TODOS,
    "catalogo:detalle": TODOS,
    "catalogo:crear": (A,),
    "catalogo:editar": (A, D),
    "catalogo:eliminar": (A,),  # baja lógica (HU-04)
    "products:list": TODOS,
    "products:detail": TODOS,
    "products:create": (A,),
    "products:update": (A, D),
    "products:delete": (A,),
    # Categorías
    "catalogo:categorias": (A, G),
    "catalogo:categoria_crear": (A,),
    "catalogo:categoria_editar": (A,),
    "catalogo:categoria_eliminar": (A,),
    # Clientes
    "pedidos:clientes": (V, A, G),
    "pedidos:cliente_detalle": (V, A, D, G),  # Depósito necesita la dirección de entrega
    "pedidos:cliente_crear": (V, A),
    "pedidos:cliente_editar": (V, A),
    "clients:list": (V, A, G),
    "clients:detail": (V, A, D, G),
    "clients:create": (V, A),
    "clients:update": (V, A),
    # Pedidos
    "pedidos:lista": TODOS,
    "pedidos:pedido_detalle": TODOS,
    "pedidos:crear": (V, A),
    "pedidos:editar": (V, A),  # solo mientras está Pendiente
    "pedidos:cancelar": (V, A),  # solo mientras está Pendiente
    "pedidos:cambiar_estado": (A, D),
    "orders:list": TODOS,
    "orders:detail": TODOS,
    "orders:create": (V, A),
    "orders:change_status": (A, D),
    # Stock
    "stock:inventory": (A, D, G),
    "stock:alerts": (A, D, G),
    "stock:movements": (A, D, G),
    "stock:movement_create": (A, D),
    "pedidos:stock_alertas": (A, D, G),
    "pedidos:movimientos": (A, D, G),
    "pedidos:movimiento_crear": (A, D),
    # Proveedores y órdenes de compra: fuera del alcance del proyecto,
    # no figuran en el menú y solo los ve el administrador del sistema.
    "suppliers:list": SOLO_SUPERUSUARIO,
    "suppliers:detail": SOLO_SUPERUSUARIO,
    "suppliers:create": SOLO_SUPERUSUARIO,
    "suppliers:update": SOLO_SUPERUSUARIO,
    "suppliers:purchase_list": SOLO_SUPERUSUARIO,
    "suppliers:purchase_detail": SOLO_SUPERUSUARIO,
    "suppliers:purchase_create": SOLO_SUPERUSUARIO,
    "suppliers:purchase_receive": SOLO_SUPERUSUARIO,
    # Usuarios
    "cuentas:user_list": (G,),
    "cuentas:user_create": (G,),
    "cuentas:user_update": (G,),
    "cuentas:user_toggle": (G,),
    "cuentas:solicitudes": SOLO_SUPERUSUARIO,
    "cuentas:resolver": SOLO_SUPERUSUARIO,
}

# Pantalla de inicio de cada rol (para los que no ven el panel principal).
INICIO_POR_ROL = {
    V: "pedidos:lista",
    D: "stock:inventory",
}


def puede(user, nombre_url):
    """Devuelve True si el usuario puede entrar a la pantalla indicada."""
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser:
        return True
    if nombre_url not in PERMISOS:
        return True
    return getattr(user, "role", None) in PERMISOS[nombre_url]
