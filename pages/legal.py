from django.shortcuts import render

DOCUMENT_VERSION = '1.0'
TERMS_VERSION = '1.1'
OFFER_VERSION = '1.1'

DOCUMENT_REVISIONS = {
    'terms': (TERMS_VERSION, '7 декабря 2026 года'),
    'offer': (OFFER_VERSION, '7 декабря 2026 года'),
}

DOCUMENTS = {
    'privacy': 'Политика обработки персональных данных',
    'consent': 'Согласие на обработку персональных данных',
    'cookies': 'Политика использования cookie',
    'terms': 'Пользовательское соглашение',
    'offer': 'Публичная оферта',
}


def document(request, document_name):
    title = DOCUMENTS[document_name]
    version, date = DOCUMENT_REVISIONS.get(document_name, (DOCUMENT_VERSION, '6 декабря 2026 года'))
    return render(request, f'legal/{document_name}.html', {
        'meta_title': f'{title} — Dav Doner Club',
        'document_title': title,
        'document_version': version,
        'document_date': date,
    })
