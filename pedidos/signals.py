import logging

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import HistorialEstadoPedido, Pedido

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Pedido)
def conservar_estado_anterior(sender, instance, **kwargs):
    if instance.pk:
        instance._estado_anterior = sender.objects.get(pk=instance.pk).estado


@receiver(post_save, sender=Pedido)
def registrar_cambio_estado(sender, instance, created, **kwargs):
    """Audita cambios de estado realizados por el servicio de dominio."""
    anterior = getattr(instance, "_estado_anterior", None)
    if not created and anterior and anterior != instance.estado:
        HistorialEstadoPedido.objects.create(
            pedido=instance,
            estado_anterior=anterior,
            estado_nuevo=instance.estado,
            usuario=getattr(instance, "_usuario_cambio", None),
        )
        logger.info(
            "Pedido #%s cambió de %s a %s",
            instance.pk,
            anterior,
            instance.estado,
        )
