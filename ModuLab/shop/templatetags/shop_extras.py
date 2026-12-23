from django import template

register = template.Library()

@register.filter
def split_email_name(value):
    """Returns the part before @ from an email address"""
    if '@' in value:
        return value.split('@')[0].capitalize()
    return value


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    """Devuelve la query string actual reemplazando solo los parámetros indicados.
    Conserva filtros multivalor (categorías, marcas, etc.)."""
    request = context.get("request")
    if request is None:
        return ""
    query = request.GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            query.pop(key, None)
        else:
            query[key] = value
    return query.urlencode()


@register.simple_tag(takes_context=True)
def query_toggle(context, key, value=None):
    """Devuelve la query string quitando un valor concreto de un parámetro
    (o el parámetro completo si no se indica valor) y reiniciando la página."""
    request = context.get("request")
    if request is None:
        return ""
    query = request.GET.copy()
    query.pop("page", None)
    if value is None:
        query.pop(key, None)
    else:
        values = [v for v in query.getlist(key) if str(v) != str(value)]
        if values:
            query.setlist(key, values)
        else:
            query.pop(key, None)
    return query.urlencode()


@register.simple_tag(takes_context=True)
def query_remove(context, *keys):
    """Devuelve la query string quitando todos los parámetros indicados."""
    request = context.get("request")
    if request is None:
        return ""
    query = request.GET.copy()
    query.pop("page", None)
    for key in keys:
        query.pop(key, None)
    return query.urlencode()
