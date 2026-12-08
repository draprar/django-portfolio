import tempfile

import pytest
from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from gallery.models import Category, Gallery, InstagramPost, InstagramPostMedia


@pytest.mark.django_db
class TestGalleryViews:
    """Tests for gallery app views"""

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_home_view(self, client):
        """Home view should render correctly and include context data"""
        category = Category.objects.create(title="Nature")
        gallery_item = Gallery.objects.create(category=category, image="images/test.jpg")

        response = client.get(reverse("gallery:gallery_home"))

        assert response.status_code == 200
        assert "categories" in response.context
        assert "selected_category" in response.context
        assert "instagram_posts" in response.context
        nature = next(c for c in response.context["categories"] if c.title == "Nature")
        assert gallery_item in nature.images.all()

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_home_defaults_responsively_and_keeps_both_view_markups(self, client):
        category = Category.objects.create(title="Nature")
        Gallery.objects.create(category=category, image="images/nature.jpg", title="mgła")

        response = client.get(reverse("gallery:gallery_home"))
        content = response.content.decode()

        assert response.status_code == 200
        assert response.context["view_mode"] == "grid"
        assert response.context["view_mode_is_default"] is True
        assert "Bazgrolę, enjoy." in content
        assert "Se bazgrolę, enjoy." not in content
        assert "is-default" in content
        assert "data-gallery-carousel" in content
        assert 'class="gallery-grid"' in content
        assert "mgła" in content
        assert 'aria-current="page"' not in content
        assert "siatka" in content
        assert "karuzela" in content
        assert "view=carousel" in content
        assert content.count("data-gallery-carousel") == 1
        assert "section-title" in content

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_home_grid_view_keeps_category_sections(self, client):
        category = Category.objects.create(title="Nature")
        Gallery.objects.create(category=category, image="images/nature.jpg", title="mgła")

        response = client.get(reverse("gallery:gallery_home") + "?view=grid")
        content = response.content.decode()

        assert response.context["view_mode"] == "grid"
        assert response.context["view_mode_is_default"] is False
        assert 'class="gallery-grid"' in content
        assert "gallery-grid-view" in content
        assert "is-grid" in content
        assert "data-gallery-carousel" in content
        assert content.count("gallery-carousel-view") == 1
        assert "section-title" in content
        assert "Nature" in content
        assert "view=grid" in content

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_carousel_can_be_selected_explicitly(self, client):
        response = client.get(reverse("gallery:gallery_home") + "?view=carousel")

        assert response.context["view_mode"] == "carousel"
        assert response.context["view_mode_is_default"] is False
        carousel_html = response.content.decode()
        assert "gallery-grid-view" in carousel_html
        assert "is-carousel" in carousel_html
        assert 'class="view-switch-link is-active"' in carousel_html
        assert "karuzela" in carousel_html

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_carousel_respects_category_filter(self, client):
        nature = Category.objects.create(title="Nature")
        animals = Category.objects.create(title="Animals")
        Gallery.objects.create(category=nature, image="images/nature.jpg", title="mgła")
        Gallery.objects.create(category=animals, image="images/animals.jpg", title="lis")

        response = client.get(reverse("gallery:gallery_home") + "?category=Nature&view=carousel")
        content = response.content.decode()

        assert response.context["view_mode"] == "carousel"
        assert "mgła" in content
        assert "lis" not in content
        assert "category=Nature" in response.context["grid_url"]
        assert "view=grid" in response.context["grid_url"]
        assert "view=carousel" in response.context["carousel_url"]
        assert content.count("data-gallery-carousel") == 1

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_carousel_is_separate_per_category(self, client):
        nature = Category.objects.create(title="Nature")
        animals = Category.objects.create(title="Animals")
        Gallery.objects.create(category=nature, image="images/nature.jpg", title="mgła")
        Gallery.objects.create(category=animals, image="images/animals.jpg", title="lis")

        response = client.get(reverse("gallery:gallery_home"))
        content = response.content.decode()

        assert content.count("data-gallery-carousel") == 2
        assert content.count("g-card-turn") == 2
        assert "data-fancybox" not in content
        assert "mgła" in content
        assert "lis" in content
        assert len(response.context["carousel_groups"]) == 2

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_carousel_keeps_instagram_album_as_one_post(self, client):
        instagram = Category.objects.create(title="Instagram", order=0)
        photo = Category.objects.create(title="Photo", order=1)
        post = InstagramPost.objects.create(
            category=instagram,
            location="Gdańsk",
            caption="muminek",
            created_at=timezone.now(),
        )
        InstagramPostMedia.objects.create(post=post, image="instagram/a.jpg", order=0)
        InstagramPostMedia.objects.create(post=post, image="instagram/b.jpg", order=1)
        Gallery.objects.create(category=photo, image="images/castle.jpg", title="Castle")

        response = client.get(reverse("gallery:gallery_home"))
        content = response.content.decode()

        assert [group["kind"] for group in response.context["carousel_groups"]] == ["instagram", "images"]
        assert content.count("ig-post-card") == 1
        assert content.count("data-carousel") == 2
        assert content.count("ig-post-slide") == 4
        assert content.count("data-gallery-carousel") == 2
        assert content.count('class="g-card"') == 2
        assert content.count("g-card-turn") == 2
        assert "data-fancybox" not in content
        assert "Poprzednie zdjęcie" in content
        assert "Gdańsk" in content
        assert "Castle" in content

        grid = client.get(reverse("gallery:gallery_home") + "?view=grid")
        grid_content = grid.content.decode()
        assert "gallery-grid-view" in grid_content
        assert grid_content.count("ig-post-card") == 1
        assert grid_content.count("ig-post-slide") == 4
        assert grid_content.count("data-gallery-carousel") == 2
        assert "data-fancybox" not in grid_content

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_home_view_filtered_by_category(self, client):
        """Home view should filter gallery by selected category"""
        category = Category.objects.create(title="Nature")
        other_category = Category.objects.create(title="Animals")
        Gallery.objects.create(category=category, image="images/nature.jpg")
        Gallery.objects.create(category=other_category, image="images/animals.jpg")

        response = client.get(reverse("gallery:gallery_home") + "?category=Nature")

        assert response.status_code == 200
        assert response.context["selected_category"] == "Nature"
        assert {c.title for c in response.context["categories"]} == {"Nature", "Animals"}

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_upload_image_view_get(self, client):
        """Admin should access upload image page"""
        User.objects.create_user(username="admin", password="password", is_staff=True)
        client.login(username="admin", password="password")

        response = client.get(reverse("gallery:upload-image"))

        assert response.status_code == 200
        assert "form" in response.context

    @override_settings(SECURE_SSL_REDIRECT=False)
    @override_settings(MEDIA_ROOT=tempfile.gettempdir())
    def test_upload_image_view_post(self, client):
        """Admin should be able to upload image"""
        User.objects.create_user(username="admin", password="password", is_staff=True)
        category = Category.objects.create(title="Nature")
        client.login(username="admin", password="password")

        test_image = SimpleUploadedFile(
            "test_image.jpg",
            b"\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00"
            b"\x80\x00\x00\x00\x00\x00\xff\xff\xff\x21"
            b"\xf9\x04\x01\x0a\x00\x01\x00\x2c\x00\x00"
            b"\x00\x00\x01\x00\x01\x00\x00\x02\x02\x4c"
            b"\x01\x00\x3b",
            content_type="image/jpeg",
        )

        response = client.post(
            reverse("gallery:upload-image"), {"category": category.id, "image": test_image, "description": "Test Image"}
        )

        assert response.status_code == 302
        assert Gallery.objects.count() == 1
        uploaded_image = Gallery.objects.first()
        assert uploaded_image.image.name.startswith("images/test_image")

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_delete_image_view(self, client):
        """Admin should delete gallery image"""
        User.objects.create_user(username="admin", password="password", is_staff=True)
        category = Category.objects.create(title="Nature")
        gallery_item = Gallery.objects.create(category=category, image="images/test.jpg")
        client.login(username="admin", password="password")

        response = client.post(reverse("gallery:delete-image", args=[gallery_item.id]))

        assert response.status_code == 302
        assert Gallery.objects.count() == 0

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_create_category_view(self, client):
        """Admin should create new category"""
        User.objects.create_user(username="admin", password="password", is_staff=True)
        client.login(username="admin", password="password")

        response = client.post(reverse("gallery:create-category"), {"title": "New Category"})

        assert response.status_code == 302
        assert Category.objects.count() == 1
        assert Category.objects.first().title == "New Category"

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_upload_image_redirects_non_admin_with_message(self, client):
        response = client.get(reverse("gallery:upload-image"), follow=True)
        assert response.status_code == 200
        messages = [m.message for m in get_messages(response.wsgi_request)]
        assert any("You do not have permission" in msg for msg in messages)

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_home_view_unknown_category_keeps_context_consistent(self, client):
        Category.objects.create(title="Nature")
        response = client.get(reverse("gallery:gallery_home") + "?category=Missing")

        assert response.status_code == 200
        assert response.context["selected_category"] == "Missing"
        assert "object_list" not in response.context
        assert list(response.context["instagram_posts"]) == []

    @override_settings(SECURE_SSL_REDIRECT=False)
    def test_gallery_api_list_includes_category_without_n_plus_one(self, client, django_assert_num_queries):
        category = Category.objects.create(title="Nature")
        Gallery.objects.create(category=category, image="images/a.jpg")
        Gallery.objects.create(category=category, image="images/b.jpg")

        # COUNT + SELECT with select_related("category"); extra category hits would fail this.
        with django_assert_num_queries(2):
            response = client.get(reverse("gallery:api-gallery"))

        assert response.status_code == 200
        payload = response.json()
        assert payload["count"] == 2
        assert {item["category"]["title"] for item in payload["results"]} == {"Nature"}
