from django.contrib.admin.apps import AdminConfig


class BIHAdminConfig(AdminConfig):
    default_site = "users.admin_site.SuperuserAdminSite"
