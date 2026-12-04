"""Inventory effects for purchases are handled by the receive view.

No save signal is registered here: a signal would duplicate the stock movement
created by the explicit, locked receive transaction.
"""
