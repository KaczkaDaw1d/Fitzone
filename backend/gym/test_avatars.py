from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient
from .models import MemberProfile


class AvatarTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('avatar@example.com', password='Strong-Pass-2026!')
        self.other = get_user_model().objects.create_user('other-avatar@example.com', password='Strong-Pass-2026!')
        self.client = APIClient(enforce_csrf_checks=True)
        self.url = '/api/account/avatar/'

    def headers(self, user=None):
        self.client.force_login(user or self.user)
        self.client.get('/api/csrf/')
        return {'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value}

    def image(self):
        output = BytesIO()
        image = Image.new('RGB', (400, 300), 'green')
        exif = Image.Exif(); exif[270] = 'private metadata'
        image.save(output, 'JPEG', exif=exif)
        return SimpleUploadedFile('photo.jpg', output.getvalue(), content_type='image/jpeg')

    def test_upload_thumbnail_private_read_and_removal(self):
        self.assertEqual(self.client.get(self.url).status_code, 403)
        headers = self.headers()
        self.assertEqual(self.client.put(self.url, {'avatar': self.image()}, format='multipart').status_code, 403)
        MemberProfile.objects.create(user=self.user, points=150)
        response = self.client.put(self.url, {'avatar': self.image()}, format='multipart', **headers)
        self.assertEqual(response.status_code, 200)
        avatar_url = response.json()['avatar_url']
        self.assertEqual(self.client.get('/api/me/').json()['avatar_url'], avatar_url)
        downloaded = self.client.get(avatar_url)
        self.assertEqual(downloaded.status_code, 200)
        self.assertEqual(downloaded['Content-Type'], 'image/webp')
        self.assertIn('private', downloaded['Cache-Control'])
        with Image.open(BytesIO(downloaded.content)) as image:
            self.assertEqual(image.size, (256, 256))
            self.assertFalse(image.getexif())
        self.assertNotIn(b'private metadata', downloaded.content)
        self.assertLess(len(downloaded.content), 65536)
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 150)
        self.headers(self.other)
        self.assertEqual(self.client.get(avatar_url).status_code, 404)
        self.assertIsNone(self.client.get('/api/me/').json()['avatar_url'])
        headers = self.headers()
        self.assertEqual(self.client.delete(self.url).status_code, 403)
        self.assertEqual(self.client.delete(self.url, **headers).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 150)

    def test_invalid_and_large_uploads_are_rejected(self):
        headers = self.headers()
        for file in [SimpleUploadedFile('fake.png', b'<script>alert(1)</script>', content_type='image/png'),
                     SimpleUploadedFile('large.jpg', b'a' * (3 * 1024 * 1024 + 1), content_type='image/jpeg')]:
            response = self.client.put(self.url, {'avatar': file}, format='multipart', **headers)
            self.assertEqual(response.status_code, 400)
        self.assertFalse(MemberProfile.objects.filter(user=self.user, avatar_set=True).exists())

