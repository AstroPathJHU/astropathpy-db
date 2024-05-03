{% if obj.display %}
   {% if is_own_page %}
:py:property:`{{ obj.id }}`
==============={{ "=" * obj.id | length }}

   {% endif %}
.. py:property:: {{ obj.id}}
   {% if obj.annotation %}
   :type: {{ obj.annotation }}
   {% endif %}
   {% for property in obj.properties %}
   :{{ property }}:
   {% endfor %}

   {% if obj.docstring %}
   {{ obj.docstring|indent(3) }}
   {% endif %}

{% endif %}

