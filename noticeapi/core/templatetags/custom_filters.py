from django import template

register = template.Library()
 
@register.filter
def times(number):
    """Returns a range of numbers from 1 to the given number"""
    return range(1, int(number) + 1) 