"""Publish transactional facts without importing any notification subscriber."""

from django.dispatch import Signal


stock_became_constrained = Signal()
checkout_changed = Signal()
