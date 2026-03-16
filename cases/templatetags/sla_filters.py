import datetime
from django import template

register = template.Library()


@register.filter(name='timesince_filter')
def timesince_filter(value):
    if not isinstance(value, datetime.timedelta):
        return str(value)
    
    total_seconds = int(value.total_seconds())
    if total_seconds <= 0:
        return "0m"
    
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or not parts:
        parts.append(f"{minutes}m")
    
    return " ".join(parts)
