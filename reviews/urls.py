from django.urls import path
from . import views


urlpatterns = [
    path("add/<int:document_id>/", views.add_review, name="add_review"),
    path('contact/', views.contact, name='contact'),
    path('resources/', views.resources, name='resources'),
    path('faq/', views.faq_view, name='faq'),
    path('help-center/', views.help_center_view, name='help_center'),
    path('help-article/<int:pk>/', views.help_article_detail_view, name='help_article_detail'),
    path('terms/', views.terms, name='terms'),
    path('privacy/', views.privacy, name='privacy'),
]
