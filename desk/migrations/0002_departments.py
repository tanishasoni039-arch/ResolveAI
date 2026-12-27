from django.db import migrations

def seed_departments(apps,schema_editor):
    department = apps.get_model("desk","Department")
    for name in ["Facilities","Electrical Maintenance","Housekeeping","Academic Affairs","IT Services","Administration","Campus Security","Help Desk"]:
        department.objects.get_or_create(name=name)

class Migration(migrations.Migration):
    dependencies = [("desk","0001_initial")]
    operations = [migrations.RunPython(seed_departments,migrations.RunPython.noop)]
