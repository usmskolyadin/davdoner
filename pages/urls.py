from django.urls import path

from . import views
from .legal import DOCUMENTS, document

app_name = 'pages'

urlpatterns = [
    path('', views.home, name='home'),
] + [
    path(f'legal/{name}/', document, {'document_name': name}, name=name)
    for name in DOCUMENTS
]
