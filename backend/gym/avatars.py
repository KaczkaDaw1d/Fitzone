from io import BytesIO
import uuid
import warnings

from django.http import HttpResponse
from django.utils.cache import patch_vary_headers
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MemberProfile


def avatar_url(user):
    profile = MemberProfile.objects.filter(user=user, avatar_set=True).values('avatar_version').first()
    return f'/api/account/avatar/?v={profile["avatar_version"]}' if profile else None


def thumbnail(upload):
    if upload.size > 3 * 1024 * 1024:
        raise ValidationError('Zdjęcie może mieć maksymalnie 3 MB.')
    try:
        raw = upload.read(3 * 1024 * 1024 + 1)
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw), formats=['JPEG', 'PNG', 'WEBP']) as image:
                if image.width * image.height > 16_000_000 or getattr(image, 'is_animated', False):
                    raise ValidationError('Wybierz nieruchome zdjęcie do 16 megapikseli.')
                image.load()
                image = ImageOps.exif_transpose(image).convert('RGBA')
                image = ImageOps.fit(image, (256, 256), method=Image.Resampling.LANCZOS)
                output = BytesIO()
                # No EXIF or original metadata is retained.
                image.save(output, 'WEBP', quality=85, method=4)
                result = output.getvalue()
                if len(result) > 65536: raise ValidationError('Wybierz prostsze lub mniejsze zdjęcie.')
                return result
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombWarning, Image.DecompressionBombError):
        raise ValidationError('Nieprawidłowe zdjęcie. Wybierz plik JPG, PNG lub WebP.')


class AvatarView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        profile = MemberProfile.objects.filter(user=request.user, avatar_set=True).first()
        if not profile: raise NotFound('Nie ustawiono awatara.')
        response = HttpResponse(bytes(profile.avatar), content_type='image/webp')
        response['Cache-Control'] = 'private, max-age=3600'
        response['X-Content-Type-Options'] = 'nosniff'
        patch_vary_headers(response, ['Cookie'])
        return response

    def put(self, request):
        upload = request.FILES.get('avatar')
        if not upload: raise ValidationError('Wybierz zdjęcie.')
        data = thumbnail(upload)
        profile, _ = MemberProfile.objects.get_or_create(user=request.user)
        profile.avatar = data
        profile.avatar_set = True
        profile.avatar_version = uuid.uuid4()
        profile.save(update_fields=['avatar', 'avatar_set', 'avatar_version'])
        return Response({'avatar_url': avatar_url(request.user), 'detail': 'Awatar został zapisany.'})

    def delete(self, request):
        MemberProfile.objects.filter(user=request.user).update(avatar=b'', avatar_set=False, avatar_version=uuid.uuid4())
        return Response({'avatar_url': None, 'detail': 'Awatar został usunięty.'})

