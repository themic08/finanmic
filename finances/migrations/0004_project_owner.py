from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_legacy_owners(apps, schema_editor):
    Project = apps.get_model("finances", "Project")
    Membership = Project.members.through
    Movement = apps.get_model("finances", "FinancialMovement")
    db = schema_editor.connection.alias

    for project in Project.objects.using(db).all().iterator():
        member_ids = list(
            Membership.objects.using(db)
            .filter(project_id=project.pk)
            .order_by("id")
            .values_list("user_id", flat=True)
        )
        if not member_ids:
            continue
        earliest_movement_owner = (
            Movement.objects.using(db)
            .filter(item__project_id=project.pk, created_by_id__in=member_ids)
            .order_by("created_at", "pk")
            .values_list("created_by_id", flat=True)
            .first()
        )
        project.owner_id = earliest_movement_owner or member_ids[0]
        project.save(update_fields=["owner"], using=db)


class Migration(migrations.Migration):
    dependencies = [
        ("finances", "0003_financialitem_icon"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="project",
            name="owner",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="owned_finance_projects",
                to=settings.AUTH_USER_MODEL,
                verbose_name="propietario",
            ),
        ),
        migrations.RunPython(assign_legacy_owners, migrations.RunPython.noop),
    ]
