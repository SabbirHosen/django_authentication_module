"""
User Admin Configuration

Enhanced admin interface for user management with custom actions,
filters, and UI improvements.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.utils import timezone
from django.db.models import Count

from .models import User, Role, OTP, UserSession


# =============================================================================
# Inline Admin Classes
# =============================================================================

class UserSessionInline(admin.TabularInline):
    """Inline display of user sessions."""
    model = UserSession
    extra = 0
    readonly_fields = ['token_id', 'ip_address', 'device_info', 'is_active', 'created_at', 'expires_at']
    can_delete = True
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


class OTPInline(admin.TabularInline):
    """Inline display of user OTPs."""
    model = OTP
    extra = 0
    readonly_fields = ['code', 'purpose', 'attempts', 'created_at', 'expires_at']
    can_delete = True

    def has_add_permission(self, request, obj=None):
        return False


# =============================================================================
# Custom Filters
# =============================================================================

class ActiveSessionsFilter(admin.SimpleListFilter):
    """Filter users by active session count."""
    title = _('active sessions')
    parameter_name = 'active_sessions'

    def lookups(self, request, model_admin):
        return (
            ('yes', _('Has active sessions')),
            ('no', _('No active sessions')),
        )

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            return queryset.filter(sessions__is_active=True).distinct()
        if self.value() == 'no':
            return queryset.exclude(sessions__is_active=True)
        return queryset


class VerificationStatusFilter(admin.SimpleListFilter):
    """Filter users by verification and active status."""
    title = _('account status')
    parameter_name = 'account_status'

    def lookups(self, request, model_admin):
        return (
            ('verified_active', _('Verified & Active')),
            ('unverified', _('Unverified')),
            ('inactive', _('Inactive')),
            ('deleted', _('Soft Deleted')),
        )

    def queryset(self, request, queryset):
        if self.value() == 'verified_active':
            return queryset.filter(is_email_verified=True, is_active=True, is_deleted=False)
        if self.value() == 'unverified':
            return queryset.filter(is_email_verified=False, is_deleted=False)
        if self.value() == 'inactive':
            return queryset.filter(is_active=False, is_deleted=False)
        if self.value() == 'deleted':
            return queryset.filter(is_deleted=True)
        return queryset


# =============================================================================
# Role Admin
# =============================================================================

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Admin configuration for Role model."""
    list_display = ['name', 'description', 'user_count', 'is_default', 'permissions_count', 'created_at']
    list_filter = ['is_default', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'is_default')
        }),
        (_('Permissions'), {
            'fields': ('permissions',),
            'description': 'Enter permissions as a JSON list: ["can_view", "can_edit"]'
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def user_count(self, obj):
        """Show number of users with this role."""
        count = obj.users.filter(is_deleted=False).count()
        return format_html(
            '<span style="color: {};">{}</span>',
            '#28a745' if count > 0 else '#6c757d',
            count
        )
    user_count.short_description = _('Users')
    user_count.admin_order_field = 'user_count'

    def permissions_count(self, obj):
        """Show number of permissions."""
        count = len(obj.permissions) if obj.permissions else 0
        return count
    permissions_count.short_description = _('Permissions')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            user_count=Count('users', filter=admin.models.Q(users__is_deleted=False))
        )


# =============================================================================
# User Admin
# =============================================================================

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Enhanced admin configuration for User model."""

    # List display
    list_display = [
        'email', 'full_name_display', 'role_badge', 'status_badges',
        'auth_provider_badge', 'sessions_count', 'last_login_display', 'date_joined'
    ]
    list_display_links = ['email', 'full_name_display']

    # Filters
    list_filter = [
        VerificationStatusFilter,
        ActiveSessionsFilter,
        'is_staff',
        'is_superuser',
        'auth_provider',
        'role',
        ('date_joined', admin.DateFieldListFilter),
        ('last_login_at', admin.DateFieldListFilter),
    ]

    # Search
    search_fields = ['email', 'first_name', 'last_name', 'phone', 'id']

    # Ordering
    ordering = ['-created_at']
    date_hierarchy = 'date_joined'

    # Inlines
    inlines = [OTPInline, UserSessionInline]

    # Fieldsets for edit view
    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        (_('Personal Information'), {
            'fields': ('first_name', 'last_name', 'phone', 'date_of_birth', 'bio'),
        }),
        (_('Profile'), {
            'fields': ('avatar', 'avatar_preview'),
        }),
        (_('Permissions & Role'), {
            'fields': (
                'is_active', 'is_staff', 'is_superuser', 'is_email_verified',
                'role', 'groups', 'user_permissions'
            ),
        }),
        (_('Authentication'), {
            'fields': ('auth_provider', 'google_id'),
            'classes': ('collapse',),
        }),
        (_('Login History'), {
            'fields': ('last_login_at', 'last_login_ip', 'last_login'),
            'classes': ('collapse',),
        }),
        (_('Timestamps'), {
            'fields': ('date_joined', 'created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
        (_('Soft Delete'), {
            'fields': ('is_deleted', 'deleted_at'),
            'classes': ('collapse',),
        }),
    )

    # Fieldsets for add view
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2'),
        }),
        (_('Personal Information (Optional)'), {
            'classes': ('wide',),
            'fields': ('first_name', 'last_name'),
        }),
    )

    # Read-only fields
    readonly_fields = [
        'date_joined', 'last_login', 'last_login_at', 'last_login_ip',
        'created_at', 'updated_at', 'deleted_at', 'avatar_preview'
    ]

    # Actions
    actions = [
        'activate_users',
        'deactivate_users',
        'verify_emails',
        'unverify_emails',
        'soft_delete_users',
        'restore_users',
        'clear_all_sessions',
    ]

    # -------------------------------------------------------------------------
    # Custom Display Methods
    # -------------------------------------------------------------------------

    def full_name_display(self, obj):
        """Display full name or email if no name."""
        name = obj.full_name
        if name:
            return name
        return format_html('<span style="color: #6c757d;">—</span>')
    full_name_display.short_description = _('Name')
    full_name_display.admin_order_field = 'first_name'

    def role_badge(self, obj):
        """Display role as a colored badge."""
        if obj.role:
            colors = {
                'admin': '#dc3545',
                'moderator': '#fd7e14',
                'user': '#28a745',
            }
            color = colors.get(obj.role.name.lower(), '#6c757d')
            return format_html(
                '<span style="background-color: {}; color: white; padding: 3px 8px; '
                'border-radius: 3px; font-size: 11px; font-weight: bold;">{}</span>',
                color, obj.role.name.upper()
            )
        return format_html('<span style="color: #6c757d;">—</span>')
    role_badge.short_description = _('Role')
    role_badge.admin_order_field = 'role__name'

    def status_badges(self, obj):
        """Display status badges for verified, active, deleted."""
        badges = []

        # Deleted status (highest priority)
        if obj.is_deleted:
            badges.append(format_html(
                '<span style="background-color: #343a40; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px; margin-right: 3px;">DELETED</span>'
            ))
            return format_html(''.join(badges))

        # Active status
        if obj.is_active:
            badges.append(format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px; margin-right: 3px;">ACTIVE</span>'
            ))
        else:
            badges.append(format_html(
                '<span style="background-color: #dc3545; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px; margin-right: 3px;">INACTIVE</span>'
            ))

        # Verified status
        if obj.is_email_verified:
            badges.append(format_html(
                '<span style="background-color: #17a2b8; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px;">VERIFIED</span>'
            ))
        else:
            badges.append(format_html(
                '<span style="background-color: #ffc107; color: black; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px;">UNVERIFIED</span>'
            ))

        return format_html(''.join(badges))
    status_badges.short_description = _('Status')

    def auth_provider_badge(self, obj):
        """Display auth provider as badge."""
        colors = {
            'email': '#6c757d',
            'google': '#4285f4',
        }
        color = colors.get(obj.auth_provider, '#6c757d')
        icon = '📧' if obj.auth_provider == 'email' else '🔷'
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 6px; '
            'border-radius: 3px; font-size: 10px;">{} {}</span>',
            color, icon, obj.auth_provider.upper()
        )
    auth_provider_badge.short_description = _('Provider')
    auth_provider_badge.admin_order_field = 'auth_provider'

    def sessions_count(self, obj):
        """Display active sessions count."""
        count = obj.sessions.filter(is_active=True).count()
        if count > 0:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 8px; '
                'border-radius: 10px; font-size: 11px;">{}</span>',
                count
            )
        return format_html('<span style="color: #6c757d;">0</span>')
    sessions_count.short_description = _('Sessions')

    def last_login_display(self, obj):
        """Display last login with relative time."""
        if obj.last_login_at:
            delta = timezone.now() - obj.last_login_at
            if delta.days == 0:
                if delta.seconds < 3600:
                    time_str = f'{delta.seconds // 60}m ago'
                else:
                    time_str = f'{delta.seconds // 3600}h ago'
                color = '#28a745'
            elif delta.days < 7:
                time_str = f'{delta.days}d ago'
                color = '#17a2b8'
            elif delta.days < 30:
                time_str = f'{delta.days // 7}w ago'
                color = '#ffc107'
            else:
                time_str = f'{delta.days // 30}mo ago'
                color = '#dc3545'

            return format_html(
                '<span style="color: {};" title="{}">{}</span>',
                color, obj.last_login_at.strftime('%Y-%m-%d %H:%M'), time_str
            )
        return format_html('<span style="color: #6c757d;">Never</span>')
    last_login_display.short_description = _('Last Login')
    last_login_display.admin_order_field = 'last_login_at'

    def avatar_preview(self, obj):
        """Display avatar image preview."""
        if obj.avatar and hasattr(obj.avatar, 'url'):
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px; '
                'border-radius: 5px; border: 1px solid #ddd;" />',
                obj.avatar.url
            )
        return format_html('<span style="color: #6c757d;">No avatar</span>')
    avatar_preview.short_description = _('Avatar Preview')

    # -------------------------------------------------------------------------
    # Custom Actions
    # -------------------------------------------------------------------------

    @admin.action(description=_('Activate selected users'))
    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} user(s) activated.')

    @admin.action(description=_('Deactivate selected users'))
    def deactivate_users(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} user(s) deactivated.')

    @admin.action(description=_('Mark emails as verified'))
    def verify_emails(self, request, queryset):
        count = queryset.update(is_email_verified=True)
        self.message_user(request, f'{count} user(s) marked as verified.')

    @admin.action(description=_('Mark emails as unverified'))
    def unverify_emails(self, request, queryset):
        count = queryset.update(is_email_verified=False)
        self.message_user(request, f'{count} user(s) marked as unverified.')

    @admin.action(description=_('Soft delete selected users'))
    def soft_delete_users(self, request, queryset):
        count = 0
        for user in queryset:
            if not user.is_deleted:
                user.is_deleted = True
                user.deleted_at = timezone.now()
                user.save()
                count += 1
        self.message_user(request, f'{count} user(s) soft deleted.')

    @admin.action(description=_('Restore soft-deleted users'))
    def restore_users(self, request, queryset):
        count = 0
        for user in queryset:
            if user.is_deleted:
                user.is_deleted = False
                user.deleted_at = None
                user.save()
                count += 1
        self.message_user(request, f'{count} user(s) restored.')

    @admin.action(description=_('Clear all sessions for selected users'))
    def clear_all_sessions(self, request, queryset):
        count = 0
        for user in queryset:
            count += user.sessions.filter(is_active=True).update(is_active=False)
        self.message_user(request, f'{count} session(s) cleared.')

    # -------------------------------------------------------------------------
    # Override Methods
    # -------------------------------------------------------------------------

    def get_queryset(self, request):
        """Include soft-deleted users in admin."""
        return User.all_objects.all().select_related('role').prefetch_related('sessions')

    def get_readonly_fields(self, request, obj=None):
        """Make email readonly for existing users."""
        if obj:
            return self.readonly_fields + ['email']
        return self.readonly_fields


# =============================================================================
# OTP Admin
# =============================================================================

@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    """Admin configuration for OTP model."""
    list_display = [
        'user_email', 'purpose_badge', 'code_display', 'attempts_display',
        'status_badge', 'created_at', 'expires_at'
    ]
    list_filter = ['purpose', 'created_at', ('expires_at', admin.DateFieldListFilter)]
    search_fields = ['user__email', 'code']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'

    actions = ['delete_expired_otps']

    def user_email(self, obj):
        """Display user email."""
        return obj.user.email
    user_email.short_description = _('User')
    user_email.admin_order_field = 'user__email'

    def purpose_badge(self, obj):
        """Display purpose as colored badge."""
        colors = {
            'verification': '#17a2b8',
            'login': '#28a745',
            'password_reset': '#ffc107',
        }
        color = colors.get(obj.purpose, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: {}; padding: 2px 6px; '
            'border-radius: 3px; font-size: 10px;">{}</span>',
            color, 'white' if obj.purpose != 'password_reset' else 'black',
            obj.purpose.upper().replace('_', ' ')
        )
    purpose_badge.short_description = _('Purpose')
    purpose_badge.admin_order_field = 'purpose'

    def code_display(self, obj):
        """Display OTP code with styling."""
        return format_html(
            '<code style="background-color: #f8f9fa; padding: 2px 6px; '
            'border-radius: 3px; font-family: monospace;">{}</code>',
            obj.code
        )
    code_display.short_description = _('Code')

    def attempts_display(self, obj):
        """Display attempts with color coding."""
        max_attempts = 3
        if obj.attempts >= max_attempts:
            color = '#dc3545'
        elif obj.attempts > 0:
            color = '#ffc107'
        else:
            color = '#28a745'
        return format_html(
            '<span style="color: {};">{}/{}</span>',
            color, obj.attempts, max_attempts
        )
    attempts_display.short_description = _('Attempts')

    def status_badge(self, obj):
        """Display validity status."""
        if obj.is_valid:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px;">VALID</span>'
            )
        return format_html(
            '<span style="background-color: #dc3545; color: white; padding: 2px 6px; '
            'border-radius: 3px; font-size: 10px;">EXPIRED</span>'
        )
    status_badge.short_description = _('Status')

    @admin.action(description=_('Delete expired OTPs'))
    def delete_expired_otps(self, request, queryset):
        count = 0
        for otp in queryset:
            if not otp.is_valid:
                otp.delete()
                count += 1
        self.message_user(request, f'{count} expired OTP(s) deleted.')


# =============================================================================
# User Session Admin
# =============================================================================

@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """Admin configuration for UserSession model."""
    list_display = [
        'user_email', 'ip_address', 'device_short', 'status_badge',
        'created_at', 'last_activity', 'expires_at'
    ]
    list_filter = ['is_active', 'created_at', ('expires_at', admin.DateFieldListFilter)]
    search_fields = ['user__email', 'ip_address', 'device_info', 'token_id']
    readonly_fields = ['token_id', 'created_at', 'last_activity']
    ordering = ['-created_at']
    date_hierarchy = 'created_at'

    actions = ['deactivate_sessions', 'delete_expired_sessions']

    def user_email(self, obj):
        """Display user email."""
        return obj.user.email
    user_email.short_description = _('User')
    user_email.admin_order_field = 'user__email'

    def device_short(self, obj):
        """Display shortened device info."""
        if obj.device_info:
            # Show first 50 chars with tooltip
            short = obj.device_info[:50] + '...' if len(obj.device_info) > 50 else obj.device_info
            return format_html(
                '<span title="{}" style="cursor: help;">{}</span>',
                obj.device_info, short
            )
        return format_html('<span style="color: #6c757d;">—</span>')
    device_short.short_description = _('Device')

    def status_badge(self, obj):
        """Display session status."""
        now = timezone.now()
        if not obj.is_active:
            return format_html(
                '<span style="background-color: #6c757d; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px;">INACTIVE</span>'
            )
        if obj.expires_at < now:
            return format_html(
                '<span style="background-color: #dc3545; color: white; padding: 2px 6px; '
                'border-radius: 3px; font-size: 10px;">EXPIRED</span>'
            )
        return format_html(
            '<span style="background-color: #28a745; color: white; padding: 2px 6px; '
            'border-radius: 3px; font-size: 10px;">ACTIVE</span>'
        )
    status_badge.short_description = _('Status')

    @admin.action(description=_('Deactivate selected sessions'))
    def deactivate_sessions(self, request, queryset):
        count = queryset.filter(is_active=True).update(is_active=False)
        self.message_user(request, f'{count} session(s) deactivated.')

    @admin.action(description=_('Delete expired sessions'))
    def delete_expired_sessions(self, request, queryset):
        now = timezone.now()
        count = queryset.filter(expires_at__lt=now).delete()[0]
        self.message_user(request, f'{count} expired session(s) deleted.')


# =============================================================================
# Admin Site Customization
# =============================================================================

admin.site.site_header = _('Django API Admin')
admin.site.site_title = _('Django API')
admin.site.index_title = _('Administration')
