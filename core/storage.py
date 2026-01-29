"""
Flexible File Storage System

Automatically switches between local storage and S3 based on environment configuration.
Use `default_storage` or the custom storage classes in your model FileFields.

Usage in models:
    from core.storage import UploadToPath

    class MyModel(models.Model):
        image = models.ImageField(upload_to=UploadToPath('images'))
        document = models.FileField(upload_to=UploadToPath('documents'))
"""
import os
import uuid
from django.conf import settings
from django.core.files.storage import default_storage
from django.utils.deconstruct import deconstructible


def get_storage_backend():
    """
    Get the appropriate storage backend based on settings.
    Returns S3 storage if configured, otherwise default (local) storage.
    """
    # Storage is configured in settings based on USE_S3 env variable
    return default_storage


@deconstructible
class UploadToPath:
    """
    Generates upload path for files with UUID filenames.

    This class is deconstructible, making it compatible with Django migrations.

    Args:
        folder: The subfolder name (e.g., 'avatars', 'documents')
        use_uuid: If True, generates unique filename using UUID (default: True)

    Usage:
        class MyModel(models.Model):
            image = models.ImageField(upload_to=UploadToPath('images'))
    """

    def __init__(self, folder: str, use_uuid: bool = True):
        self.folder = folder
        self.use_uuid = use_uuid

    def __call__(self, instance, filename):
        """Generate the upload path."""
        ext = os.path.splitext(filename)[1].lower()

        if self.use_uuid:
            new_filename = f"{uuid.uuid4().hex}{ext}"
        else:
            base_name = os.path.splitext(filename)[0]
            safe_name = "".join(c for c in base_name if c.isalnum() or c in '-_')
            new_filename = f"{safe_name}{ext}"

        return os.path.join(self.folder, new_filename)

    def __eq__(self, other):
        return (
            isinstance(other, UploadToPath) and
            self.folder == other.folder and
            self.use_uuid == other.use_uuid
        )


@deconstructible
class UploadToUserPath:
    """
    Generates upload path organized by user ID.

    This class is deconstructible, making it compatible with Django migrations.

    Args:
        folder: The subfolder name (e.g., 'avatars', 'documents')

    Usage:
        class UserDocument(models.Model):
            user = models.ForeignKey(User, on_delete=models.CASCADE)
            file = models.FileField(upload_to=UploadToUserPath('documents'))
    """

    def __init__(self, folder: str):
        self.folder = folder

    def __call__(self, instance, filename):
        """Generate the upload path with user ID."""
        ext = os.path.splitext(filename)[1].lower()
        new_filename = f"{uuid.uuid4().hex}{ext}"

        # Get user ID (handle both user field and if instance is User model)
        if hasattr(instance, 'user_id'):
            user_id = instance.user_id
        elif hasattr(instance, 'id'):
            user_id = instance.id
        else:
            user_id = 'unknown'

        return os.path.join(self.folder, str(user_id), new_filename)

    def __eq__(self, other):
        return isinstance(other, UploadToUserPath) and self.folder == other.folder


# Backward compatibility aliases
def upload_to_path(folder: str, use_uuid: bool = True):
    """Backward compatible function that returns UploadToPath instance."""
    return UploadToPath(folder, use_uuid)


def delete_file(file_field):
    """
    Delete a file from storage.

    Args:
        file_field: The FileField or ImageField instance

    Usage:
        delete_file(user.avatar)
    """
    if file_field and file_field.name:
        storage = file_field.storage
        if storage.exists(file_field.name):
            storage.delete(file_field.name)


def get_file_url(file_field):
    """
    Get the URL for a file, handling both local and S3 storage.

    Args:
        file_field: The FileField or ImageField instance

    Returns:
        The file URL or None if no file
    """
    if file_field and file_field.name:
        return file_field.url
    return None


# Allowed file extensions for validation
ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
ALLOWED_DOCUMENT_EXTENSIONS = ['.pdf', '.doc', '.docx', '.txt', '.xls', '.xlsx']


def validate_file_extension(filename: str, allowed_extensions: list) -> bool:
    """
    Validate file extension.

    Args:
        filename: The filename to validate
        allowed_extensions: List of allowed extensions (e.g., ['.jpg', '.png'])

    Returns:
        True if valid, False otherwise
    """
    ext = os.path.splitext(filename)[1].lower()
    return ext in allowed_extensions


def get_file_size_mb(file) -> float:
    """
    Get file size in MB.

    Args:
        file: The file object

    Returns:
        File size in MB
    """
    if hasattr(file, 'size'):
        return file.size / (1024 * 1024)
    return 0
