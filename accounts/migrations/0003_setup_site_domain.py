from django.db import migrations


def setup_site_domain(apps, schema_editor):
    Site = apps.get_model('sites', 'Site')
    Site.objects.update_or_create(
        id=1,
        defaults={
            'domain': 'sehatahkim.me',
            'name': 'SehaTahkim'
        }
    )


def reverse_setup(apps, schema_editor):
    Site = apps.get_model('sites', 'Site')
    Site.objects.filter(id=1).update(domain='example.com', name='example.com')


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_user_experience_years_user_full_name_ar_and_more'),
        ('sites', '0002_alter_domain_unique'),
    ]

    operations = [
        migrations.RunPython(setup_site_domain, reverse_setup),
    ]
