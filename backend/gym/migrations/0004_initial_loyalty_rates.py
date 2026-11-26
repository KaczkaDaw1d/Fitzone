from django.db import migrations


def set_initial_rates(apps, schema_editor):
    for name in ['Plan', 'Order']:
        model = apps.get_model('gym', name)
        model.objects.filter(days=1).update(points_per_visit=5)
        model.objects.filter(days__gte=90).update(points_per_visit=20)


class Migration(migrations.Migration):
    dependencies = [('gym', '0003_order_points_per_visit_plan_points_per_visit_and_more')]
    operations = [migrations.RunPython(set_initial_rates, migrations.RunPython.noop)]

