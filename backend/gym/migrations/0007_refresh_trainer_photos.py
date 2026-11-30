from django.db import migrations


PHOTOS = [
    ('anna-nowak', 16966329, 'https://www.pexels.com/photo/female-trainer-instructing-a-male-athlete-16966329/',
     20418608, 'https://www.pexels.com/photo/portrait-of-woman-in-top-at-gym-20418608/'),
    ('michal-wojcik', 17883763, 'https://www.pexels.com/photo/man-with-a-trainer-at-the-gym-17883763/',
     17210052, 'https://www.pexels.com/photo/portrait-of-man-at-gym-17210052/'),
    ('julia-kowalska', 7697769, 'https://www.pexels.com/photo/a-personal-trainer-handing-a-dumbbell-to-her-client-7697769/',
     6739925, 'https://www.pexels.com/photo/woman-writing-on-whiteboard-6739925/'),
    ('tomasz-zielinski', 35986386, 'https://www.pexels.com/photo/personal-trainer-assisting-with-incline-dumbbell-press-35986386/',
     14591530, 'https://www.pexels.com/photo/portrait-of-man-in-gym-14591530/'),
]


def update_photos(apps, schema_editor, reverse=False):
    trainers = apps.get_model('gym', 'Trainer').objects.using(schema_editor.connection.alias)
    for slug, new_id, new_source, old_id, old_source in PHOTOS:
        photo_id, source = (old_id, old_source) if reverse else (new_id, new_source)
        trainers.filter(slug=slug).update(
            photo_url=f'https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w=800',
            photo_source=source,
        )


def forwards(apps, schema_editor): update_photos(apps, schema_editor)
def backwards(apps, schema_editor): update_photos(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [('gym', '0006_gymclass_description')]
    operations = [migrations.RunPython(forwards, backwards)]

