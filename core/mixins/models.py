"""
Model Mixins

Provides reusable model functionality.
"""
import uuid
from django.db import models
from django.utils import timezone


class TimestampMixin(models.Model):
    """
    Adds created_at and updated_at timestamp fields.

    Usage:
        class MyModel(TimestampMixin, models.Model):
            name = models.CharField(max_length=100)
    """
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Timestamp when the record was created"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when the record was last updated"
    )

    class Meta:
        abstract = True


class SoftDeleteManager(models.Manager):
    """Manager that filters out soft-deleted records by default."""

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)

    def with_deleted(self):
        """Include soft-deleted records in queryset."""
        return super().get_queryset()

    def deleted_only(self):
        """Only return soft-deleted records."""
        return super().get_queryset().filter(is_deleted=True)


class AllObjectsManager(models.Manager):
    """Manager that returns all records including soft-deleted."""
    pass


class SoftDeleteMixin(models.Model):
    """
    Adds soft delete functionality to models.

    Instead of permanently deleting records, marks them as deleted.

    Usage:
        class MyModel(SoftDeleteMixin, models.Model):
            name = models.CharField(max_length=100)

        # Soft delete
        obj.delete()  # Sets is_deleted=True

        # Hard delete (permanent)
        obj.hard_delete()

        # Restore
        obj.restore()

        # Query only active records (default)
        MyModel.objects.all()

        # Query including deleted
        MyModel.objects.with_deleted()

        # Query only deleted
        MyModel.objects.deleted_only()

        # Or use all_objects manager
        MyModel.all_objects.all()
    """
    is_deleted = models.BooleanField(
        default=False,
        db_index=True,
        help_text="Soft delete flag"
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when the record was soft deleted"
    )

    objects = SoftDeleteManager()
    all_objects = AllObjectsManager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        """Soft delete the record."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

    def hard_delete(self, using=None, keep_parents=False):
        """Permanently delete the record."""
        super().delete(using=using, keep_parents=keep_parents)

    def restore(self):
        """Restore a soft-deleted record."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at'])


class UUIDMixin(models.Model):
    """
    Uses UUID as primary key instead of auto-increment integer.

    Benefits:
    - Globally unique identifiers
    - Harder to guess/enumerate
    - Better for distributed systems
    - Safe to expose in URLs

    Usage:
        class MyModel(UUIDMixin, models.Model):
            name = models.CharField(max_length=100)

        # ID will be UUID
        obj.id  # e.g., "550e8400-e29b-41d4-a716-446655440000"
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier"
    )

    class Meta:
        abstract = True


class BaseModel(TimestampMixin, models.Model):
    """
    Base model with timestamps.

    Use this as the base class for most models.

    Usage:
        class MyModel(BaseModel):
            name = models.CharField(max_length=100)
    """

    class Meta:
        abstract = True
        ordering = ['-created_at']


class BaseUUIDModel(UUIDMixin, TimestampMixin, models.Model):
    """
    Base model with UUID primary key and timestamps.

    Use this when you need UUID IDs.

    Usage:
        class MyModel(BaseUUIDModel):
            name = models.CharField(max_length=100)
    """

    class Meta:
        abstract = True
        ordering = ['-created_at']


class SoftDeleteBaseModel(SoftDeleteMixin, TimestampMixin, models.Model):
    """
    Base model with soft delete and timestamps.

    Usage:
        class MyModel(SoftDeleteBaseModel):
            name = models.CharField(max_length=100)
    """

    class Meta:
        abstract = True
        ordering = ['-created_at']


class SoftDeleteUUIDModel(UUIDMixin, SoftDeleteMixin, TimestampMixin, models.Model):
    """
    Full-featured base model with UUID, soft delete, and timestamps.

    Usage:
        class MyModel(SoftDeleteUUIDModel):
            name = models.CharField(max_length=100)
    """

    class Meta:
        abstract = True
        ordering = ['-created_at']
